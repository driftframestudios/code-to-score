"""Compare tool order and recorded judge decisions against held-out policy cases."""

import asyncio
import json
from contextlib import closing
from uuid import UUID

from . import judge


def agreement(outputs, reference_outputs):
    """A refusal can be the correct decision. Count agreement separately from passes.

    >>> votes = {"order": False, "judge": True}
    >>> [v["score"] for v in agreement(votes, {"valid": False})]
    [True, False]
    """
    return [
        {"key": key, "score": outputs[key] == reference_outputs["valid"]}
        for key in ("order", "judge")
    ]


def compare(rows):
    """Evaluate both reviewers on the same cases with LangSmith's local runner."""
    if judge.summarize(rows)["status"] == "incomplete":
        raise ValueError("Check both sets of twelve cases before comparing decisions.")

    from langsmith import Client, tracing_context
    from langsmith.schemas import Example

    held = [row for row in rows if row["split"] == "evaluation"]
    decisions = {
        row["index"]: {"order": row["order"], "judge": row["score"]} for row in held
    }
    examples = [
        Example(
            id=UUID(int=row["index"] + 1),
            inputs={"index": row["index"]},
            outputs={"valid": row["label"] == "pass", "label": row["label"]},
        )
        for row in held
    ]

    def replay_decisions(inputs):
        return decisions[inputs["index"]]

    # Keep both the target runs and the evaluator feedback on this machine.
    client = Client(
        api_url="http://127.0.0.1",
        api_key="",
        auto_batch_tracing=False,
        tracing_mode="langsmith",
    )
    with closing(client), tracing_context(enabled=False, client=client):
        results = client.evaluate(
            replay_decisions,
            data=examples,
            evaluators=[agreement],
            upload_runs=False,
            disable_evaluator_tracing=True,
            max_concurrency=0,
            experiment_prefix="decision-review",
        )
        missed = {"order": [], "judge": []}
        pending = {example.id: example.outputs["label"] for example in examples}
        for result in results:
            case = result["example"].id
            feedback = result["evaluation_results"]["results"]
            scores = {item.key: item.score for item in feedback}
            if (
                result["run"].error
                or case not in pending
                or len(feedback) != len(missed)
                or scores.keys() != missed.keys()
            ):
                raise ValueError("Check both evaluator results for each case.")
            label = pending.pop(case)
            for name, matched in scores.items():
                if type(matched) is not bool:
                    raise ValueError("Expect a boolean score for each reviewer.")
                if not matched:
                    missed[name].append(label)

    if pending:
        raise ValueError("Run the full held-out set before reporting agreement.")
    return missed


def main():
    rows = judge.replay(
        asyncio.run(judge.study()), json.loads(judge.RECORD.read_text(encoding="utf8"))
    )
    try:
        missed = compare(rows)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    count = sum(row["split"] == "evaluation" for row in rows)
    for key, name in (("order", "Tool order"), ("judge", "Recorded judge")):
        print(f"{name} agreed with policy on {count - len(missed[key])}/{count}.")
        if missed[key]:
            print("Disagreements:", ", ".join(missed[key]))


if __name__ == "__main__":
    main()
