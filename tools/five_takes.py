"""Replay the written notes of the four recorded routes without model calls."""

import json
from pathlib import Path
from statistics import median

from score.freeplay import CHOICES, read_request
from score.inference.replies import choice_schema, read_choices
from score.mcp_mix import parse_mix
from score.mix_trace import trace

TAKES = Path(__file__).resolve().parents[1] / "planning" / "five-takes.json"


def replay():
    data = json.loads(TAKES.read_text(encoding="utf8"))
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
    replay()
