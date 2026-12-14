"""Request a Window Seat preview from a pinned local model."""

import argparse
import asyncio
import re
import sqlite3
from dataclasses import dataclass
from time import monotonic

from .briefs import BRIEFS
from .context import compact


@dataclass(frozen=True, slots=True)
class Model:
    name: str = "qwen3:8b"
    digest: str = "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41"

    def __post_init__(self):
        if (
            not re.fullmatch(r"[a-z0-9][a-z0-9._-]*:[a-z0-9][a-z0-9._-]*", self.name)
            or "cloud" in self.name
            or not re.fullmatch("[a-f0-9]{64}", self.digest)
        ):
            raise ValueError("Choose a local name:tag and its full SHA-256 digest.")


def messages(content: dict) -> list[tuple[str, str]]:
    """Send approved rhythms. Keep project identifiers and access decisions local."""
    choices = [{"bar": e["bar"], "slots": e["slots"]} for e in content["examples"]]
    prompt = {
        "request": BRIEFS[content["brief"]],
        "guitar": content["guitar"],
        "plucks": content["plucks"],
        "preference": content["preference"],
        "choices": choices,
    }
    return [
        (
            "system",
            (
                "Choose a replacement pluck rhythm. Slots are eighths from 0 to 7. "
                "Use preference space for fewer hits, motion for more hits. "
                'Reply only with {"source_bar":N} where N is one listed bar number.'
            ),
        ),
        ("human", compact(prompt)),
    ]


def schema(bars: tuple[int, ...]) -> dict:
    """Narrow the model's choices to the phrases this project may use.

    >>> choices = (49, 57)
    >>> schema(choices)["properties"]["source_bar"]["enum"]
    [49, 57]
    >>> schema(choices[:1])["properties"]["source_bar"]["enum"]
    [49]
    """
    if not bars:
        raise ValueError("Select a phrase the project can use.")
    return {
        "type": "object",
        "properties": {"source_bar": {"type": "integer", "enum": list(bars)}},
        "required": ["source_bar"],
        "additionalProperties": False,
    }


async def audition(selection, packet, lane, *, measurements=None):
    """Route the selected bars through the same score checks as a recorded take."""
    from .local_ollama import Problem, Unavailable
    from .suggestion import source

    async def choose(content, check):
        bars = tuple(e["bar"] for e in content["examples"])
        received = await lane.run(
            messages(content), schema(bars), timing=measurements, check=check
        )
        start = monotonic()
        try:
            source(packet.request, bars, received.content)
        except ValueError:
            raise Unavailable(Problem.REPLY) from None
        if measurements is not None:
            measurements["validation"] = monotonic() - start
        return received.content

    return await selection.rehearse(packet, async_adapter=choose)


def main():
    from .context import Selection
    from .library import Library, examples
    from .search import TextSearchUnavailable
    from .session import ROOT
    from .session_store import session
    from .suggestion import Request

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("ready", *BRIEFS))
    parser.add_argument("--name", help="new preview name")
    parser.add_argument("--base", type=int, help="accepted revision from session status")
    parser.add_argument("--bar", type=int, default=9)
    parser.add_argument("--model", help="installed local name:tag")
    parser.add_argument("--digest", help="approved full model SHA-256")
    args = parser.parse_args()
    if (args.model is None) != (args.digest is None):
        parser.error("Specify --model and --digest together.")
    if args.action != "ready" and (args.base is None or not args.name):
        parser.error("Choose a new --name and the current --base revision.")
    try:
        from .local_ollama import Lane, Unavailable
    except ImportError:
        parser.exit(1, "Use the optional local environment in score/gateway.md.\n")

    try:
        model = Model() if args.model is None else Model(args.model, args.digest)
        lane = Lane(model)
        if args.action == "ready":
            asyncio.run(lane.run(seconds=5))
            print(f"Installed · Ollama · {model.name} · {model.digest}")
            return
        request = Request(args.name, args.base, args.bar, args.action)
        with Library() as library, session(ROOT / "history.sqlite3") as db:
            library.rebuild(examples())
            selection = Selection(db, library)
            timing = {}
            packet = selection.pack(request)
            outcome = asyncio.run(audition(selection, packet, lane, measurements=timing))
        if outcome.path is None:
            parser.exit(1, outcome.reason + "\n")
        print(
            f"Ollama · {model.name} · {model.digest[:12]} · source bar {outcome.trace[-1].source_bar}"
        )
        print(
            " · ".join(
                f"{key} {round(seconds * 1000)} ms" for key, seconds in timing.items()
            )
        )
        print(outcome.path.resolve().as_uri())
    except Unavailable as error:
        parser.exit(1, f"{error.problem.value} Keep playing the accepted track.\n")
    except KeyboardInterrupt:
        parser.exit(130, "Stopped. Check session status before requesting a new take.\n")
    except (OSError, sqlite3.Error, TextSearchUnavailable, ValueError) as error:
        parser.exit(1, f"Check the rehearsal. {error}\n")


if __name__ == "__main__":
    main()
