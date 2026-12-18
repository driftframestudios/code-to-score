"""Compare Free Play rhythms locally. Let the musician request a new groove."""

import argparse
import asyncio
import json
import os
import sys
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager, nullcontext
from dataclasses import dataclass, field
from operator import gt, lt
from typing import Literal

from . import mix_worker, sandbox
from .context import PREFERENCES, compact
from .freeplay import GROOVES
from .inference.models import load
from .inference.protocol import Problem, ReplyError, Unavailable
from .inference.replies import choice_schema, read_choices
from .mcp_mix import CHOICES, describe, mix_result, mix_server, parse_mix
from .operator_log import add_diagnostic_option, diagnostic_logging

REVIEW_SECONDS = 30


@dataclass
class Turn:
    """One immutable source mix, one listener, at most five dispatches.

    Only rhythm and groove can change. Two reply names can play the same eighths.

    >>> turn = Turn(deadline=60)
    >>> turn.visit([1, 5, 7], "House"), turn.visit([7], "House")
    (True, True)
    >>> turn.visit([1, 5, 7], "House")
    False
    """

    deadline: float
    models: int = field(default=0, init=False)
    tools: int = field(default=0, init=False)
    _heard: set[tuple[tuple[int, ...], str]] = field(default_factory=set, init=False)

    def visit(self, slots: list[int], groove: str) -> bool:
        key = tuple(slots), groove
        if key in self._heard:
            return False
        self._heard.add(key)
        return True

    def check(self) -> float:
        seconds = self.deadline - asyncio.get_running_loop().time()
        if seconds <= 0:
            raise TimeoutError
        return seconds

    def reserve(self, kind: Literal["model", "tool"]) -> float:
        # Reserve on the event loop before a tool or model can yield.
        seconds = self.check()
        if kind == "model" and self.models < 2:
            self.models += 1
        elif kind == "tool" and self.tools < mix_worker.CALLS:
            self.tools += 1
        else:
            raise Unavailable(Problem.EXHAUSTED)
        return seconds


@dataclass(frozen=True)
class Choice:
    part: Literal["reply", "groove"]
    goal: str
    options: dict[str, list]
    previous: list


async def choose(turn: Turn, choice: Choice, lane, current: Callable[[], bool]) -> str:
    """Ask only about approved patterns. Keep mix URLs and model metadata local."""
    if len(choice.options) == 1 or lane is None:
        rank = min if choice.goal == "space" else max
        return rank(choice.options, key=lambda name: len(choice.options[name]))

    from langchain_core.prompt_values import ChatPromptValue
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.runnables import RunnableLambda
    from langsmith import tracing_context

    schema = choice_schema({choice.part: list(choice.options)})
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Select one pattern by name. Return JSON with just the requested field.",
            ),
            (
                "human",
                "Choose {part} for {goal}. Current eighths {previous}. Options {options}.",
            ),
        ]
    )

    async def generate(formatted: ChatPromptValue) -> str:
        # Each role gets one attempt. Both roles share this turn's remaining time.
        seconds = turn.reserve("model")
        reply = await lane.run(
            formatted.to_messages(), schema, seconds=min(seconds, 15), check=current
        )
        return reply.content

    def verify(content: str) -> str:
        return read_choices(content, schema)[choice.part]

    ranker = prompt | RunnableLambda(generate) | RunnableLambda(verify)
    with tracing_context(enabled=False):
        return await ranker.ainvoke(
            {
                "part": choice.part,
                "goal": "more space" if choice.goal == "space" else "more motion",
                "previous": compact(choice.previous),
                "options": compact(choice.options),
            }
        )


@dataclass(frozen=True)
class Take:
    link: str
    slots: tuple[int, ...]
    groove: str

    @classmethod
    def read(cls, row):
        return cls(row["link"], tuple(row["answer_slots"]), row["mix"]["groove"])


@dataclass(frozen=True)
class Review:
    original: Take
    proposed: Take
    backing: str


Listener = Callable[[Review], Awaitable[str]]


class MixClient:
    """One request at a time. A failed exchange ends this comparison."""

    def __init__(self, mix, turn, current, channel):
        self.turn = turn
        self._current = current
        self._original = describe(mix)
        self._channel = channel
        self._server = mix_server(self._original["link"]) if channel is None else None
        self._closed = self._busy = False

    def check(self):
        self.turn.check()
        if self._closed or not self._current():
            raise Unavailable(Problem.STALE)

    async def _direct(self, name, args):
        # Close the read-only MCP session before any listener or model wait.
        from mcp import Client, MCPError

        try:
            async with Client(self._server) as client:
                self.check()
                response = await client.call_tool(name, args)
        except* (MCPError, Unavailable):
            # The SDK can group the tool failure with its transport cleanup.
            raise Unavailable(Problem.STALE) from None
        except* TimeoutError:
            raise TimeoutError from None
        if response.is_error:
            raise Unavailable(Problem.STALE)
        return response.structured_content

    async def call(self, name, args=None):
        if self._closed or self._busy:
            raise Unavailable(Problem.STALE)
        self._busy = True
        self.check()
        self.turn.reserve("tool")
        args = mix_worker.arguments(name, {} if args is None else args)
        if self._channel is None:
            result = await self._direct(name, args)
        else:
            serial = self.turn.tools
            request = {"id": serial, "name": name, "arguments": args}
            expected = mix_result(self._original, name, args)
            exact = mix_worker.frame({"id": serial, "result": expected}, reply=True)
            # Honor queued cancellation or withdrawal before exposing arguments.
            await asyncio.sleep(0)
            self.check()
            await self._channel.send(mix_worker.frame(request))
            response = await self._channel.read()
            await asyncio.sleep(0)
            # Compare bytes before decoding. Even a changed type, duplicate key
            # or unrelated link fails. Only decode our own checked projection.
            if response != exact:
                raise sandbox.IsolationError()
            result = json.loads(exact)["result"]
        self.check()
        self._busy = False
        return result


@asynccontextmanager
async def mix_client(query, *, isolated=False, current=lambda: True):
    """Use one fixed mix and one turn, including admission and any review wait."""
    turn = Turn(asyncio.get_running_loop().time() + REVIEW_SECONDS)
    mix = parse_mix(query)
    if not current():
        raise Unavailable(Problem.STALE)
    worker = sandbox.job("mix") if isolated else nullcontext()
    async with asyncio.timeout_at(turn.deadline):
        async with worker as channel:
            if isolated:
                if channel is None:
                    raise sandbox.IsolationError()
                await asyncio.sleep(0)
            client = MixClient(mix, turn, current, channel)
            client.check()
            if isolated:
                await channel.send(mix_worker.frame(mix))
            try:
                yield client
            finally:
                client._closed = True
        # Recheck before releasing a result after job cleanup.
        turn.check()
        if not current():
            raise Unavailable(Problem.STALE)


async def produce(
    query: str,
    goal: str,
    *,
    lane=None,
    listen: Listener | None = None,
    isolated=False,
    current=lambda: True,
):
    """Run one local MCP conversation. Returning a preview leaves the score untouched."""

    if goal not in PREFERENCES:
        raise ValueError("Choose space or motion.")
    model = lane.model if lane is not None else None

    def approved():
        if not current():
            raise Unavailable(Problem.STALE)
        if model is not None:
            presets = load()
            if not presets.active or presets.find(presets.active) != model:
                raise Unavailable(Problem.CHANGED)
        return True

    def end(reason, row, message=""):
        turn.check()
        return {
            "status": reason,
            "message": message,
            "link": row["link"],
            "answer_slots": row["answer_slots"],
            "tools": turn.tools,
            "models": turn.models,
        }

    async with mix_client(query, isolated=isolated, current=approved) as client:
        turn, tool = client.turn, client.call
        original = await tool("read_mix")
        mix = original["mix"]
        slots = original["answer_slots"]
        turn.visit(slots, mix["groove"])
        result = await tool("compare_replies")
        if result["next"] == "ask_musician":
            return end("ask_musician", original, result["message"])
        fits = lt if goal == "space" else gt
        rows = {
            row["mix"]["reply"]: row
            for row in result["alternatives"]
            if fits(len(row["answer_slots"]), len(slots))
        }
        if not rows:
            return end("ask_musician", original, "Try another call or the opposite goal.")
        approved()
        options = {name: row["answer_slots"] for name, row in rows.items()}
        name = await choose(turn, Choice("reply", goal, options, slots), lane, approved)
        approved()
        proposed = rows[name]
        if not turn.visit(proposed["answer_slots"], mix["groove"]):
            return end("repeated", original)
        if listen is None:
            return end("audition", proposed)

        backing = "" if mix["mute"][2] == "1" else "drums"
        if backing and "bassline" not in mix and mix["mute"][1] == "0":
            backing = "drums and linked bass"
        decision = await listen(Review(Take.read(original), Take.read(proposed), backing))
        turn.check()
        if decision not in ("reply", "groove") or (decision == "groove" and not backing):
            return end("original", original)
        approved()
        if decision == "reply":
            return end("audition", proposed)

        kicks = {k: list(v[0]) for k, v in GROOVES.items() if k != mix["groove"]}
        choice = Choice("groove", goal, kicks, original["written"]["kick"])
        groove = await choose(turn, choice, lane, approved)
        approved()
        if not turn.visit(proposed["answer_slots"], groove):
            return end("repeated", original)
        plan = {key: proposed["mix"][key] for key in CHOICES}
        changed = await tool("try_arrangement", plan | {"groove": groove})
        approved()
        return end("audition", changed)


async def review(offer: Review) -> str:
    for label, take in [("Original", offer.original), ("Reply", offer.proposed)]:
        print(f"{label} · {take.slots} · {take.groove}\n{take.link}")
    extra = f" · g for new {offer.backing}" if offer.backing else ""
    print(f"r for reply{extra} · Enter for original", flush=True)
    # A blocked input thread would outlive the turn and hold the process open.
    if sys.platform == "win32" and sys.stdin.isatty():
        import msvcrt

        while not msvcrt.kbhit():
            await asyncio.sleep(0.05)
        key = msvcrt.getwch()
    else:
        if sys.platform == "win32":
            return "original"
        import select

        while not select.select([sys.stdin], [], [], 0)[0]:
            await asyncio.sleep(0.05)
        key = os.read(sys.stdin.fileno(), 64).strip().decode("utf8", "replace")
    return {"g": "groove", "r": "reply"}.get(key.lower(), "original")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mix", required=True, help="Free Play music query")
    parser.add_argument("--goal", required=True, choices=PREFERENCES)
    parser.add_argument("--review", action="store_true", help="choose the next part")
    parser.add_argument("--model", action="store_true", help="use a soundchecked model")
    parser.add_argument(
        "--isolated", action="store_true", help="require isolated mix tools only"
    )
    add_diagnostic_option(parser)
    args = parser.parse_args()
    try:
        lane = None
        if args.model:
            from .local_ollama import ManagedLane

            presets = load()
            if not presets.active:
                parser.error("Soundcheck a local model in Free Play first.")
            lane = ManagedLane(presets.find(presets.active))
        with diagnostic_logging(args.diagnostic_log):
            result = asyncio.run(
                produce(
                    args.mix,
                    args.goal,
                    lane=lane,
                    listen=review if args.review else None,
                    isolated=args.isolated,
                )
            )
    except ModuleNotFoundError as error:
        if error.name not in {"mcp", "httpx", "langchain_core", "langchain_ollama"}:
            raise
        parser.exit(1, "Run with uv run --locked --extra local --extra mcp.\n")
    except TimeoutError:
        parser.exit(1, "[deadline] Keep the current mix and request a fresh comparison.\n")
    except (ReplyError, Unavailable) as problem:
        parser.exit(1, f"[{problem.code}] {problem}\n")
    except sandbox.IsolationError as error:
        parser.exit(1, f"{error}\n")
    except (ValueError, OSError):
        parser.exit(1, "Check the Free Play link and local model settings.\n")
    except KeyboardInterrupt:
        parser.exit(130, "Stopped. Your original mix is ready.\n")
    print(
        "Mix tools ·",
        "isolated" if args.isolated else "direct",
        "· model",
        "separate local runner" if args.model else "off",
        file=sys.stderr,
    )
    print(compact(result))


if __name__ == "__main__":
    main()
