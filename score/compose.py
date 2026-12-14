"""Arrange named motifs as a sequence or duet, then read or play the same events."""

import argparse
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from .accompaniment import STYLES, VOICES, Attack, mix
from .export import publish, wav
from .motifs import pick

MAX_BARS = 64
MAX_ATTACKS = 2048
MAX_VISITS = 4096
MAX_BYTES = 65536


@dataclass(frozen=True, slots=True)
class Passage:
    steps: int
    notes: tuple[Attack, ...]


def combine(parts: Iterable[Passage], parallel: bool) -> Passage:
    """Reuse immutable parts. Shifting an occurrence leaves its siblings intact.

    >>> empty = Passage(8, ())
    >>> combine([empty, empty], False).steps
    16
    >>> combine([empty, empty], True).steps
    8
    """
    length = 0
    notes = []
    for part in parts:
        start = 0 if parallel else length
        length = max(length, start + part.steps)
        if length > 8 * MAX_BARS or len(notes) + len(part.notes) > MAX_ATTACKS:
            raise ValueError("Limit the arrangement to 64 bars and 2,048 attacks.")
        notes.extend(replace(n, step=n.step + start) for n in part.notes)
    return Passage(length, tuple(notes))


def whole(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Choose a whole number from {low} through {high}.")
    return value


def arrange(parts: dict, root) -> Passage:
    """Expand one bounded expression. A named phrase can appear on several paths."""
    remaining = MAX_VISITS

    def walk(node, depth=0, active=()):
        nonlocal remaining
        remaining -= 1
        if remaining < 0 or depth > 32:
            raise ValueError("Simplify the arrangement or split it into sections.")
        if isinstance(node, str):
            if node in active:
                raise ValueError("Circular phrase reference. Check the named parts.")
            if node not in parts:
                raise ValueError("Choose a defined part.")
            return walk(parts[node], depth + 1, (*active, node))
        if not isinstance(node, dict):
            raise TypeError("Supply a part name or a score operation.")

        def child(expr):
            return walk(expr, depth + 1, active)

        keys = node.keys()
        if {"play", "voice"} <= keys <= {"play", "voice", "transpose"}:
            if node["voice"] not in VOICES or not isinstance(node["play"], str):
                raise ValueError("Choose a named motif and a glass, keys or guitar voice.")
            motif = pick(node["play"], whole(node.get("transpose", 0), -24, 24))
            notes = tuple(
                Attack(step, node["voice"], pitch)
                for step, chord in enumerate(motif.slots)
                for pitch in chord
            )
            return Passage(len(motif.slots), notes)
        if keys == {"then"} or keys == {"together"}:
            group = next(iter(node.values()))
            if not isinstance(group, list) or not 1 <= len(group) <= MAX_BARS:
                raise ValueError("Group between 1 and 64 parts.")
            return combine((child(expr) for expr in group), "together" in node)
        if keys == {"repeat", "times"}:
            count = whole(node["times"], 1, MAX_BARS)
            return combine([child(node["repeat"])] * count, False)
        if keys == {"gate", "before"}:
            part = child(node["gate"])
            end = whole(node["before"], 1, part.steps)
            return Passage(part.steps, tuple(n for n in part.notes if n.step < end))
        if keys == {"echo", "after"}:
            part = child(node["echo"])
            delay = whole(node["after"], 1, part.steps - 1)
            tail = tuple(
                replace(n, step=n.step + delay, gain=n.gain * 0.45)
                for n in part.notes
                if n.step + delay < part.steps
            )
            if len(part.notes) + len(tail) > MAX_ATTACKS:
                raise ValueError("Reduce the echoes to stay within 2,048 attacks.")
            return Passage(part.steps, part.notes + tail)
        raise ValueError("Use play, then, together, repeat, gate or echo with its fields.")

    result = walk(root)
    return Passage(result.steps, tuple(sorted(result.notes, key=lambda n: n.step)))


def distinct(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Give each field and part a unique name.")
    return data


def load(path: Path):
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Choose a score of at most 64 KiB.")
    plan = json.loads(data.decode("utf-8"), object_pairs_hook=distinct)
    if not isinstance(plan, dict) or plan.keys() != {"parts", "form", "backing"}:
        raise ValueError("Supply parts, form and backing.")
    if not isinstance(plan["parts"], dict):
        raise TypeError("Give the parts names.")
    song = arrange(plan["parts"], plan["form"])
    bars = plan["backing"]
    if (
        not isinstance(bars, list)
        or len(bars) * 8 != song.steps
        or any(style not in STYLES for style in bars)
    ):
        raise ValueError(f"Choose warm, half or bare for each of {song.steps // 8} bars.")
    return song, tuple(bars)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path, help="path to a local JSON score")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--trace", action="store_true", help="print attacks as JSON")
    mode.add_argument("-o", type=Path, help="destination WAV")
    args = parser.parse_args()
    try:
        song, bars = load(args.score)
        if args.trace:
            print(json.dumps({"bars": bars, "attacks": [asdict(n) for n in song.notes]}))
            return
        target = args.o or Path("rehearsals") / (args.score.stem + ".wav")
        if target.suffix.lower() != ".wav" or target.resolve() == args.score.resolve():
            parser.error("Choose a separate .wav destination.")
        publish(target, wav(mix(list(song.notes), bars)))
    except (TypeError, ValueError, OSError, RecursionError) as exc:
        parser.exit(1, f"Check the score or output path. {exc}\n")
    print(f"{len(bars)} bars · {len(bars) * 2} seconds · 120 BPM")
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
