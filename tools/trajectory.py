"""Rehearse one Window Seat decision through the local tool registry and LangGraph."""

import argparse
import asyncio
import json
from dataclasses import dataclass, replace
from functools import partial
from itertools import pairwise
from pathlib import Path
from time import monotonic
from typing import TypedDict

from score.briefs import BRIEFS
from score.context import Selection, arrange
from score.library import Library, examples
from score.session_store import session
from score.suggestion import Request
from score.tools import Answer, GrantDenied, Grants, Tools

# Only these public, synthetic fixtures enter the graph. The optional evaluation
# stack never receives a musician's project, session or model response.
PREVIEWS = {"preview": "push", "space": "sparse", "double": "together"}
CASES = (*PREVIEWS, "check", "denied", "empty", "limit")
ROUTE = ("read_selection", "find_phrase", "answer", "preview")


@dataclass(frozen=True)
class Step:
    tool: str
    outcome: str
    hits: tuple[int, ...] = ()
    source: int | None = None

    def public(self):
        row = {"tool": self.tool, "outcome": self.outcome}
        if self.tool == "find_phrase":
            row["hits"] = list(self.hits)
        if self.source is not None:
            row["source"] = self.source
        return row


@dataclass(frozen=True)
class Trace:
    steps: tuple[Step, ...]
    stop: str

    def public(self):
        return {"steps": [step.public() for step in self.steps], "stop": self.stop}


class State(TypedDict):
    steps: tuple[Step, ...]
    stop: str | None


def _stop(last: Step, *, check_only: bool, remaining: int) -> str | None:
    """The same two tools can finish a lookup or leave a preview unfinished.

    >>> found = Step("find_phrase", "ok", (57, 49))
    >>> _stop(found, check_only=True, remaining=0)
    'checked'
    >>> _stop(found, check_only=False, remaining=0)
    'limit'
    """
    if last.outcome != "ok":
        return last.outcome
    if check_only and last.tool == "find_phrase":
        return "checked"
    if last.tool == "preview":
        return "review"
    if remaining == 0:
        return "limit"
    return None


async def rehearse(case: str, *, mood: str | None = None) -> Trace:
    """Execute a fixed case in memory. Return the order, public bars and outcome."""
    from langgraph.graph import END, START, StateGraph
    from langsmith import tracing_context

    if type(case) is not str or case not in CASES:
        raise ValueError("Choose a published Window Seat rehearsal.")
    if mood is not None and (
        type(mood) is not str or mood not in BRIEFS or mood != PREVIEWS.get(case, mood)
    ):
        raise ValueError("Use the named preview’s mood or choose a lookup or stop case.")
    request = Request("sample", 0, 9, mood or PREVIEWS.get(case, "push"))
    budget = 2 if case == "limit" else len(ROUTE)
    access = Grants(sources=frozenset()) if case == "empty" else Grants()

    with tracing_context(enabled=False), session(Path(":memory:")) as db, Library() as lib:
        lib.rebuild(examples())
        room = Selection(db, lib, grants=lambda: access)
        # Keep the context packet, registry and audio outside graph state.
        payload = {}
        tools = Tools(
            db,
            request,
            deadline=monotonic() + 45,
            grants=lambda: access,
            lookup=lambda _: tuple(item["bar"] for item in payload["examples"]),
        )

        async def dispatch(tool: str) -> Step:
            nonlocal access, payload
            if tool == "find_phrase":
                payload = json.loads(room.pack(request).content)
                hits = await tools.call(tool)
                return Step(tool, "ok" if hits else "empty", hits)
            if tool == "answer":
                raw = arrange(payload)
                if case == "denied":
                    # Withdraw drafting permission after the read. Search stays allowed.
                    access = replace(access, operations=access.operations - {"answer"})
                try:
                    await tools.call(tool, Answer(raw))
                except GrantDenied:
                    return Step(tool, "refused")
                return Step(tool, "ok", source=json.loads(raw)["source_bar"])
            await tools.call(tool)
            return Step(tool, "ok")

        async def run(state: State, *, tool: str) -> State:
            try:
                step = await dispatch(tool)
            except TimeoutError:
                step = Step(tool, "deadline")
            steps = (*state["steps"], step)
            stop = _stop(step, check_only=case == "check", remaining=budget - len(steps))
            return {"steps": steps, "stop": stop}

        graph = StateGraph(State)
        graph.add_edge(START, ROUTE[0])

        def next_step(state: State) -> str:
            return END if state["stop"] else ROUTE[len(state["steps"])]

        for name, successor in pairwise((*ROUTE, END)):
            graph.add_node(name, partial(run, tool=name))
            if successor == END:
                graph.add_edge(name, END)
            else:
                graph.add_conditional_edges(name, next_step, [END, successor])
        result = await graph.compile().ainvoke(
            {"steps": (), "stop": None}, {"recursion_limit": len(ROUTE) + 1}
        )
        return Trace(result["steps"], result["stop"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--mood", choices=BRIEFS, help="Choose a lookup or stop case mood.")
    args = parser.parse_args()
    if args.case in PREVIEWS and args.mood not in (None, PREVIEWS[args.case]):
        parser.error("Choose check, denied, empty or limit to vary the mood.")
    print(json.dumps(asyncio.run(rehearse(args.case, mood=args.mood)).public()))
