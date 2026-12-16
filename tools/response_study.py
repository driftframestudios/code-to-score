"""Recount the recorded trial locally with Python's standard library."""

import csv
from collections import Counter
from itertools import product
from math import ceil
from pathlib import Path

ROUTES = ("llama", "compact", "clef-flash")
ENGINES = ("chromium", "webkit")
DATA = Path(__file__).resolve().parents[1] / "planning" / "response-study.csv"


def percentile(values, fraction):
    """Use the nearest rank, including the slower call in the upper tail.

    >>> percentile([1390, 202, 1234], 0.95)
    1390
    """
    return sorted(values)[ceil(len(values) * fraction) - 1]


def read():
    with DATA.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    expected = {
        (f"{editor}{n:02}", str(repeat), route)
        for editor, n, repeat, route in product("FA", range(1, 21), range(1, 4), ROUTES)
    }
    if Counter((r["brief"], r["repeat"], r["route"]) for r in rows) != Counter(expected):
        raise ValueError("Each brief needs all three repeats on all three routes.")
    for r in rows:
        for engine in ENGINES:
            if int(r[f"{engine}_first_frame"]) < 0:
                raise ValueError("Missing audio evidence.")
            if r["brief"].startswith("F") and (
                int(r[f"{engine}_bar"]) < 1 or int(r[f"{engine}_margin_ms"]) <= 0
            ):
                raise ValueError("Missing playback time or buffer scheduled too late.")
    return rows


def matched(row):
    return row["requested"] == row["chosen"]


def bootstrap(rows):
    """Enumerate paired resamples by adding one whole brief at a time."""
    distribution = Counter({0: 1})
    for editor in "FA":
        deltas = Counter()
        for r in rows:
            if r["requested"] and r["brief"].startswith(editor):
                weight = {"llama": -1, "compact": 0, "clef-flash": 1}[r["route"]]
                deltas[r["brief"]] += weight * matched(r)
        if len(deltas) != 15:
            raise ValueError("Expected 15 specific requests per editor.")
        for _ in deltas:
            sums = Counter()
            for total, count in distribution.items():
                for difference in deltas.values():
                    sums[total + difference] += count
            distribution = sums
    # Integer ranks keep the tails exact even for 15**30 possible resamples.
    rank, limits = 0, []
    for total, count in sorted(distribution.items()):
        rank += count
        while len(limits) < 2 and rank * 40 >= (1, 39)[len(limits)] * distribution.total():
            limits.append(total)
    return limits


def summarize(rows):
    specific = [r for r in rows if r["requested"]]
    free = [r for r in specific if r["brief"].startswith("F")]
    arrangement = [r for r in specific if r["brief"].startswith("A")]
    print(
        "Effect matches in Free Play and Arrangement:",
        *(sum(map(matched, group)) for group in (free, arrangement)),
    )
    free_cost = sum(
        (0.293 * int(r["tokens_in"]) + 2.253 * int(r["tokens_out"])) / 1e6
        for r in free
        if r["tokens_in"] and r["tokens_out"]
    )
    for engine in ENGINES:
        timely = [r for r in free if r[f"{engine}_bar"] == "1"]
        print(
            engine,
            "next bar / requested on next bar:",
            len(timely),
            sum(map(matched, timely)),
        )
        hits = sum(map(matched, timely))
        if hits and all(r["tokens_in"] and r["tokens_out"] for r in free):
            print("Free Play cost per timely match, USD:", round(free_cost / hits, 6))
    times = [int(r["ms"]) for r in rows]
    print("Median and p95 ms:", percentile(times, 0.5), percentile(times, 0.95))
    for field in ("chosen", "phrase"):
        choices = {}
        for r in rows:
            if not r["requested"]:
                choices.setdefault(r["brief"], set()).add(r[field])
        print("Open briefs varying", field, sum(len(v) > 1 for v in choices.values()))
    if all(r["tokens_in"] and r["tokens_out"] for r in specific):
        counts = [sum(int(r[k]) for r in specific) for k in ("tokens_in", "tokens_out")]
        print("Specific input/output tokens:", *counts)
        print("Estimated USD:", round((0.293 * counts[0] + 2.253 * counts[1]) / 1e6, 6))
    else:
        print("Token counts unavailable.")


if __name__ == "__main__":
    rows = read()
    for route in ROUTES:
        print(route)
        summarize([r for r in rows if r["route"] == route])
    print("Flash minus full, 95% interval in additional matches of 90:", bootstrap(rows))
