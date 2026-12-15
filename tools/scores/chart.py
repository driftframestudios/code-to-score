"""Two-second sections shared by the film mixes and the editable tapes."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Score:
    name: str
    style: str
    meter: str
    bpm: int
    voice: str
    seconds: int = 32

    @property
    def edit_meter(self):
        """Edit each half of the long 12/8 measure on the six-eighth grid."""
        return "6/8" if self.meter == "12/8" else self.meter


SCORES = {
    "slow-glass": Score("Slow Glass", "Ambient trap", "4/4", 120, "chime"),
    "night-dye": Score("Night Dye", "Witch house", "4/4", 120, "ember"),
    "cirrus": Score("Cirrus", "Cloud rap", "6/8", 60, "finger"),
    "slipstream": Score("Slipstream", "Drift phonk", "4/4", 120, "bell"),
    "violet-hour": Score("Violet Hour", "Trap soul", "12/8", 60, "electric"),
    "deadline": Score("Deadline", "Two-step", "4/4", 120, "pluck", 8),
}

# Written MIDI bass and upper voices, then the hook above each chord.
BOOK = {
    "slow-glass": (
        (30, (52, 57, 61, 68)),
        (38, (54, 57, 61, 64)),
        (33, (52, 56, 59, 61)),
        (28, (52, 56, 59, 66)),
    ),
    "night-dye": (
        (38, (50, 57, 65, 69)),
        (34, (53, 58, 62, 69)),
        (31, (50, 55, 58, 65)),
        (33, (52, 57, 61, 70)),
    ),
    "cirrus": (
        (32, (51, 55, 60, 70)),
        (36, (51, 55, 58, 62)),
        (29, (51, 56, 60, 67)),
        (37, (53, 56, 60, 63)),
    ),
    "slipstream": (
        (28, (52, 59, 62, 67)),
        (28, (52, 59, 64, 67)),
        (36, (52, 55, 59, 64)),
        (35, (51, 57, 60, 66)),
    ),
    "violet-hour": (
        (30, (53, 58, 61, 68)),
        (39, (54, 58, 61, 65)),
        (32, (54, 59, 63, 70)),
        (37, (53, 59, 63, 68)),
    ),
}
HOOKS = {
    "slow-glass": (
        (73, 69, 68, 66),
        (69, 73, 76, 73),
        (76, 68, 71, 73),
        (71, 76, 68, 66),
    ),
    "night-dye": (
        (69, 62, 65, 69),
        (70, 69, 65, 62),
        (67, 65, 62, 58),
        (61, 64, 69, 70),
    ),
    "cirrus": (
        (72, 75, 70, 67),
        (67, 70, 74, 75),
        (77, 72, 68, 67),
        (68, 72, 75, 77),
    ),
    "slipstream": (
        (76, 71, 67, 64),
        (67, 71, 79, 76),
        (76, 72, 71, 67),
        (71, 72, 66, 63),
    ),
    "violet-hour": (
        (70, 68, 65, 61),
        (73, 70, 66, 65),
        (71, 66, 63, 70),
        (68, 65, 63, 59),
    ),
}
# Times in seconds within one cell, then kick positions on the drum grid.
ROUTES = {
    "slow-glass": ((0, 0.625, 1.375, 1.75), (0, 6, 11, 14)),
    "night-dye": ((0, 0.75, 1, 1.5), (0, 7, 10)),
    "cirrus": ((0, 2 / 3, 1, 1 + 2 / 3), (0, 4, 9)),
    "slipstream": ((0, 0.375, 0.75, 1.5), (0, 4, 8, 12)),
    "violet-hour": ((0, 1 / 3, 5 / 6, 1.5), (0, 5, 8, 11)),
}
ROLES = (
    ("Intro",) * 2
    + ("Hook",) * 2
    + ("Call",) * 4
    + ("Drop",) * 4
    + ("Return",) * 3
    + ("Outro",)
)
Note = tuple[float, int, float]


@dataclass(frozen=True)
class Cell:
    """Notes use (seconds from cell start, MIDI pitch, duration in seconds).

    The drum grid includes the half-eighth kicks in the comparison. Snare
    positions mark the backbeat. The film plays the fills over that pattern.
    """

    role: str
    root: int
    chord: tuple[int, ...]
    grid: int
    kick: tuple[int, ...]
    snare: tuple[int, ...]
    melody: tuple[Note, ...]
    reply: tuple[Note, ...] = ()
    palette: str = ""


def _comparisons(slug):
    # Read the two saved decisions. The studio still owns note order, rhythm and pitch.
    from score.drop_context import bars
    from score.mix_trace import trace

    path = Path(__file__).resolve().parents[2] / "planning" / "five-takes.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    case = next(
        row for row in cases if row["title"].casefold() == SCORES[slug].name.casefold()
    )
    for route in ("cloud", "mlx"):
        mix = case["request"] | case["voicing"] | case["results"][route] | {"mute": "00000"}
        line = trace(mix)
        chords = bars(mix["tonic"], mix["mode"], mix["harmony"])
        for j, (bass, *pitches) in enumerate(chords[:2]):
            stack = tuple(p - 12 for p in pitches)
            call = tuple(
                (step / 4, stack[k], 0.21)
                for step, k in zip(
                    mix["call"], (0, 2, 1, 3, 2, 0, 3)[: len(mix["call"])], strict=True
                )
            )
            reply = tuple(
                (slot % 8 / 4, midi, min(0.49, (8 - slot % 8) / 4))
                for slot, midi in line["notes"]
                if slot // 8 == j
            )
            yield Cell(
                "Call",
                bass - 12 if bass >= 40 else bass,
                stack,
                16,
                tuple(round(s * 2) for s in line["kick"]),
                tuple(round(s * 2) for s in line["snare"]),
                call,
                reply,
                mix["palette"],
            )


def _deadline():
    from score import stream
    from score.band import percussion
    from score.reference.lesson import STEP_SAMPLES

    for role, ms in (("On time", 3400), ("Late", 3401)):
        trace = stream.replay(stream.recording(ms))
        for i, chord in enumerate(stream.CHORDS):
            hits = tuple(percussion(49 + i))

            def drum(name, hits=hits):
                return tuple(
                    round(j * 2 / STEP_SAMPLES) for j, key, *_ in hits if key == name
                )

            melody = tuple(
                (t / 1000 - i * 2, pitch, 0.46)
                for t, pitch in zip(trace["stream"], trace["notes"], strict=False)
                if t // 2000 == i
            )
            yield Cell(
                role,
                chord[0] - 24,
                tuple(n - 12 for n in chord),
                16,
                drum("kick"),
                drum("snare"),
                melody,
            )


def cells(slug: str) -> tuple[Cell, ...]:
    """Read the score in two-second cells, counting from zero.

    The Cirrus comparison reuses the same chord and call at eight and twelve
    seconds. Switching from Offbeats to Ripple fills three more slots.

    >>> a, b = cells("cirrus")[4:8:2]
    >>> a.chord == b.chord, a.melody == b.melody
    (True, True)
    >>> len(a.reply), len(b.reply), a.reply[0] == b.reply[0]
    (2, 5, True)
    """
    if slug == "deadline":
        return tuple(_deadline())
    times, kicks = ROUTES[slug]
    grid = 12 if SCORES[slug].edit_meter == "6/8" else 16
    comparisons = tuple(_comparisons(slug))
    if any(
        (a.root, a.chord, a.melody) != (b.root, b.chord, b.melody)
        for a, b in zip(comparisons[:2], comparisons[2:], strict=True)
    ):
        raise ValueError("Use the same chord and call in both listening windows.")
    result = []
    for i, role in enumerate(ROLES):
        if role == "Call":
            result.append(comparisons[i - 4])
            continue
        j = 0 if role == "Outro" else i % 4
        root, notes = BOOK[slug][j]
        count = 1 if role == "Outro" else 2 if i == 0 else 4
        melody = tuple((t, p, 0.85) for t, p in zip(times, HOOKS[slug][j], strict=True))[
            :count
        ]
        kick = (0, 11) if slug == "slipstream" and i >= 12 else kicks
        double = (slug == "slipstream" and i < 12) or (slug == "night-dye" and i >= 12)
        snare = (4, 12) if double else (grid // 2,)
        if role in ("Intro", "Outro"):
            kick = snare = ()
        result.append(Cell(role, root, notes, grid, kick, snare, melody))
    return tuple(result)
