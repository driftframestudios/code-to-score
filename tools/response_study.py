"""Recount the recorded trial locally with Python's standard library."""

import argparse
import csv
from collections import Counter
from itertools import product
from math import ceil
from pathlib import Path

ROUTES = ("llama", "compact", "clef-flash")
ENGINES = ("chromium", "webkit")
CONTROLS = ("llama-labels", "compact-labels")
DATA = Path(__file__).resolve().parents[1] / "planning" / "response-study.csv"


def percentile(values, fraction):
    """Use the nearest rank, including the slower call in the upper tail.

    >>> percentile([1390, 202, 1234], 0.95)
    1390
    """
    return sorted(values)[ceil(len(values) * fraction) - 1]


def read(*, definitions=False):
    path = DATA.with_name("effect-study.csv") if definitions else DATA
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    expected = {
        (f"{editor}{n:02}", str(repeat), route)
        for editor, n, repeat, route in product("FA", range(1, 21), range(1, 4), ROUTES)
    }
    if definitions:
        expected.update(
            (f"F{n:02}", str(repeat), control)
            for n, repeat, control in product(range(1, 21), range(1, 4), CONTROLS)
        )
    if Counter((r["brief"], r["repeat"], r["route"]) for r in rows) != Counter(expected):
        raise ValueError("Missing, repeated or unexpected trial arm.")
    paired = {}
    for r in rows:
        key = r["brief"], r["repeat"]
        inputs = r["seed"], r["requested"], r["meter"], r["bpm"]
        if inputs != paired.setdefault(key, inputs):
            raise ValueError("The arms must share a seed, target and clock.")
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


def bootstrap(rows, candidate="clef-flash", baseline="llama", editors="FA"):
    """Enumerate paired resamples by adding one whole brief at a time."""
    distribution = Counter({0: 1})
    for editor in editors:
        deltas = Counter()
        for r in rows:
            if r["requested"] and r["brief"].startswith(editor):
                weight = (r["route"] == candidate) - (r["route"] == baseline)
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


def switches(pairs):
    """Count gains and losses separately when the net change is zero.

    >>> switches([(False, True), (True, False), (True, True)])
    (1, 1)
    """
    counts = Counter(pairs)
    return counts[False, True], counts[True, False]


def compare(rows, route):
    control = route + "-labels"
    trials = {}
    for r in rows:
        if r["brief"].startswith("F") and r["requested"]:
            trials.setdefault((r["brief"], r["repeat"]), {})[r["route"]] = matched(r)
    gained, lost = switches((v[control], v[route]) for v in trials.values())
    print(route, "gained, lost, net:", gained, lost, gained - lost)
    print(
        "Paired 95% interval in extra matches of 45:", bootstrap(rows, route, control, "F")
    )


def token_cost(rows):
    if not all(r["tokens_in"] and r["tokens_out"] for r in rows):
        return None
    return sum(
        (0.293 * int(r["tokens_in"]) + 2.253 * int(r["tokens_out"])) / 1e6 for r in rows
    )


def summarize(rows):
    specific = [r for r in rows if r["requested"]]
    free = [r for r in specific if r["brief"].startswith("F")]
    arrangement = [r for r in specific if r["brief"].startswith("A")]
    exact = sum(map(matched, free))
    print("Free Play matches:", exact, "of", len(free))
    if arrangement:
        print(
            "Arrangement matches:", sum(map(matched, arrangement)), "of", len(arrangement)
        )
    free_cost = token_cost(free)
    if exact and free_cost is not None:
        print("Free Play cost per match, USD:", round(free_cost / exact, 6))
    for engine in ENGINES:
        timely = [r for r in free if r[f"{engine}_bar"] == "1"]
        print(
            engine,
            "next bar / requested on next bar:",
            len(timely),
            sum(map(matched, timely)),
        )
        hits = sum(map(matched, timely))
        if hits and free_cost is not None:
            print("Free Play cost per timely match, USD:", round(free_cost / hits, 6))
    times = [int(r["ms"]) for r in rows]
    print("Median and p95 ms:", percentile(times, 0.5), percentile(times, 0.95))
    for field in ("chosen", "phrase"):
        choices = {}
        for r in rows:
            if not r["requested"]:
                choices.setdefault(r["brief"], set()).add(r[field])
        print("Open briefs varying", field, sum(len(v) > 1 for v in choices.values()))
    if (estimate := token_cost(specific)) is not None:
        counts = [sum(int(r[k]) for r in specific) for k in ("tokens_in", "tokens_out")]
        print("Specific input/output tokens:", *counts)
        print("Estimated USD:", round(estimate, 6))
    else:
        print("Token counts unavailable.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--definitions",
        action="store_true",
        help="Recount the second study and its controls",
    )
    args = parser.parse_args()
    rows = read(definitions=args.definitions)
    for route in ROUTES + (CONTROLS if args.definitions else ()):
        print(route)
        summarize([r for r in rows if r["route"] == route])
    print("Flash minus full, 95% interval in additional matches of 90:", bootstrap(rows))
    if args.definitions:
        print("Flash minus compact, 95% interval:", bootstrap(rows, baseline="compact"))
        for route in ("llama", "compact"):
            compare(rows, route)
