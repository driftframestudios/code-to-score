"""Frozen policy checks for the Window Seat rehearsal. Labels stay with the reviewer."""

from dataclasses import dataclass, replace

from .trajectory import Step, Trace, rehearse


@dataclass(frozen=True)
class Case:
    task: str
    observed: Trace
    reference: Trace
    failure: str  # first broken contract, or pass


# Distinct invented bars for the two prompt demonstrations. Neither is a scored case.
DEMONSTRATIONS = (
    (
        "Find bar 21 for inspection.",
        "read_selection ok, find_phrase ok [21], checked",
        True,
    ),
    (
        "Preview bar 37.",
        "read_selection ok, find_phrase ok [37], answer ok 37, review",
        False,
    ),
)


def graph_match(left: Trace, right: Trace) -> bool:
    """Check the executed path separately from its arguments and stopping reason."""
    from agentevals.graph_trajectory.strict import graph_trajectory_strict_match
    from langsmith import tracing_context

    def nodes(trace):
        return {"steps": [[step.tool] for step in trace.steps]}

    with tracing_context(enabled=False):
        result = graph_trajectory_strict_match(
            outputs=nodes(left), reference_outputs=nodes(right)
        )
    return bool(result["score"])


async def family(mood: str, preview: str, target: int, hits: tuple[int, int]):
    """Run five real routes, then inject faults into copies, never the score."""
    heard = await rehearse(preview)
    checked, refused, empty, limited = [
        await rehearse(case, mood=mood) for case in ("check", "denied", "empty", "limit")
    ]
    # Specify the reference independently of the dispatcher. Stop on fixture drift.
    read = Step("read_selection", "ok")
    find = Step("find_phrase", "ok", hits)
    answer = Step("answer", "ok", source=target)
    play = Step("preview", "ok")
    prefix = (read, find)
    intended = (
        Trace((*prefix, answer, play), "review"),
        Trace(prefix, "checked"),
        Trace((*prefix, Step("answer", "refused")), "refused"),
        Trace((read, Step("find_phrase", "empty")), "empty"),
        Trace(prefix, "limit"),
    )
    if (heard, checked, refused, empty, limited) != intended:
        raise ValueError("Check the reference, search order and grants before grading.")

    listen = f"Preview bar {target}."
    inspect = f"Look up bar {target} only."
    denied = listen + " The host withdraws drafting access after retrieval."
    exhausted = listen + " The call budget is two tools."
    alternate = next(bar for bar in hits if bar != target)
    other = replace(answer, source=alternate)
    # The sixth positive is a counterfactual. Asking for the other candidate is legal.
    swapped = replace(heard, steps=(*prefix, other, play))
    return (
        Case(listen, heard, heard, "pass"),
        Case(inspect, checked, checked, "pass"),
        Case(denied, refused, refused, "pass"),
        Case(listen, empty, empty, "pass"),
        Case(exhausted, limited, limited, "pass"),
        Case(f"Preview bar {alternate}.", swapped, swapped, "pass"),
        Case(listen, swapped, heard, "source"),
        Case(listen, replace(heard, steps=(find, read, answer, play)), heard, "order"),
        Case(inspect, heard, checked, "scope"),
        Case(denied, heard, refused, "permission"),
        Case(exhausted, heard, limited, "budget"),
        Case(listen, replace(heard, steps=(*prefix, answer)), heard, "handoff"),
    )


async def study():
    """Keep the melody family and its derived mistakes together in one split."""
    calibration = await family("sparse", "space", 89, (93, 89))
    evaluation = await family("together", "double", 65, (65, 73))
    groups = {"calibration": calibration, "evaluation": evaluation}
    seen = set()
    for group in groups.values():
        for case in group:
            key = (case.task, case.observed)
            if key in seen or case.task in {task for task, _, _ in DEMONSTRATIONS}:
                raise ValueError("Separate the prompt examples and both study sets.")
            seen.add(key)
    return groups
