"""Replay the written notes of recorded model choices without model calls."""

import argparse
import asyncio
import json
from pathlib import Path
from statistics import median

from score.freeplay import CHOICES, read_request
from score.inference.replies import choice_schema, read_choices
from score.mcp_mix import parse_mix
from score.mix_trace import trace

TAKES = Path(__file__).resolve().parents[1] / "planning" / "five-takes.json"


async def compare_sources(data):
    """Rebuild the eligible sources, then follow the selected rhythm."""
    from score.cloud_music import comparisons

    current = await comparisons()
    for omit, row, trial in zip(
        (False, True), data["hybrid"], current["passes"], strict=True
    ):
        if row["omit"] is not omit:
            raise ValueError("Match each pass to the source permissions.")
        for route in ("hosted", "qwen", "gemma"):
            for role in trial["roles"]:
                name = role["role"]
                source = row[route][name]
                if type(source) is not int or source not in role["sources"]:
                    raise ValueError("Check the source grant for this pass.")
                played = current["sources"][source]["slots"]
                print(row["id"], route, name, source, played)


def replay(*, paired=False):
    data = json.loads(TAKES.read_text(encoding="utf8"))
    if paired:
        saved = TAKES.with_name("source-comparison.json")
        fresh = json.loads(saved.read_text(encoding="utf8"))
        asyncio.run(compare_sources(fresh))
        for item, trial in zip(data, fresh["films"], strict=True):
            if item["title"].lower().replace(" ", "-") != trial["id"]:
                raise ValueError("Match each plan to the original film.")
            for lane in ("hosted", "qwen", "gemma"):
                item["results"]["new-" + lane] = trial[lane]
    for item in data:
        request = read_request(json.dumps(item["request"]))
        base = parse_mix("call=" + "".join(map(str, request["call"])))
        print(item["title"])
        for lane, take in item["results"].items():
            plan = read_choices(
                json.dumps({k: v for k, v in take.items() if k != "ms"}),
                choice_schema(CHOICES),
            )
            written = trace(base | plan | item["voicing"])
            print(f"  {lane:6} {take['ms']:4} ms  {written}")
    for lane in data[0]["results"]:
        print(lane, median(t["results"][lane]["ms"] for t in data), "ms median")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--paired", action="store_true", help="Add the saved local and edge trials."
    )
    replay(paired=parser.parse_args().paired)
