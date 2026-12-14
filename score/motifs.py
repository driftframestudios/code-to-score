"""Named phrases on the studio's eighth-note clock.

>>> pick("reply").slots[1]
(73,)
>>> pick("chord", 2).slots[0]
(55, 60, 63, 70)
>>> pick("chord").slots[0]
(53, 58, 61, 68)
"""

import argparse
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType

from .reference.lesson import THEME
from .reference.music import CHORDS


@dataclass(frozen=True, slots=True)
class Motif:
    """Each inner tuple is one onset. An empty tuple leaves an eighth open."""

    slots: tuple[tuple[int, ...], ...]
    tags: tuple[str, ...]
    low: int = 48
    high: int = 88
    key: str = "F♯ major"
    meter: str = "4/4"
    unit: str = "eighth"
    tuning: str = "MIDI, A4 = 69 = 440 Hz"

    def __post_init__(self):
        if not isinstance(self.slots, tuple) or not self.slots:
            raise ValueError("Supply a phrase as a tuple of eighths.")
        if not isinstance(self.tags, tuple) or any(type(t) is not str for t in self.tags):
            raise ValueError("Supply mood tags as a tuple of names.")
        if not 0 <= self.low <= self.high <= 127:
            raise ValueError("Choose a range inside MIDI notes 0–127.")
        for chord in self.slots:
            if not isinstance(chord, tuple) or any(
                type(n) is not int or not self.low <= n <= self.high for n in chord
            ):
                raise ValueError(f"Keep each attack within MIDI {self.low}–{self.high}.")


BOOK = MappingProxyType(
    {
        "theme": Motif(tuple((n,) for n in THEME), ("bright", "flowing")),
        "reply": Motif(((), (73,), (), (), (78,), (), (), (70,)), ("light", "open")),
        "tide": Motif(
            ((70,), (), (73,), (77,), (), (75,), (73,), ()), ("warm", "restless")
        ),
        "chord": Motif((CHORDS[0][1], (), (), (), (), (), (), ()), ("suspended", "soft")),
    }
)


def pick(name: str, semitones: int = 0) -> Motif:
    """Transpose the attacks within the arrangement's key and register."""
    if name not in BOOK:
        raise ValueError(f"Unknown motif. Choose from {', '.join(BOOK)}.")
    if type(semitones) is not int:
        raise ValueError("Transpose by whole semitones.")
    source = BOOK[name]
    if semitones == 0:
        return source
    return replace(
        source,
        slots=tuple(tuple(n + semitones for n in chord) for chord in source.slots),
    )


def main():
    from .accompaniment import Attack, mix
    from .export import publish, wav

    parser = argparse.ArgumentParser(description="Compare a phrase over two grooves.")
    parser.add_argument("name", nargs="?", choices=tuple(BOOK), default="tide")
    parser.add_argument("--transpose", type=int, default=0, metavar="SEMITONES")
    parser.add_argument("-o", type=Path, default=Path("rehearsals/motifs.wav"))
    args = parser.parse_args()
    if args.o.suffix.lower() != ".wav":
        parser.error("Choose a .wav destination.")
    try:
        phrase = pick(args.name, args.transpose)
        events = [
            Attack(bar * 8 + step, "glass", pitch)
            for bar in range(8)
            for step, chord in enumerate(phrase.slots)
            for pitch in chord
        ]
        publish(args.o, wav(mix(events, ("warm",) * 4 + ("half",) * 4)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{phrase.key} · {phrase.meter} · {phrase.unit}s · {phrase.slots}")
    print("0:00 syncopated · 0:08 half-time")
    print(args.o.resolve().as_uri())


if __name__ == "__main__":
    main()
