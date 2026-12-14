"""Super Reel by Driftframe Studios, Apache-2.0. See afterglow.md and reference/LICENSE.

Adapted from score.py and score_editions.py. Store each sound once, carry sounding
tails into the next bar, and share one instrument bank across all three edits.
"""

import argparse
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .afterglow_cues import (
    ARPEGGIO,
    BAR,
    BARS,
    DANCE_BARS,
    FINAL_CHORD,
    MASTER_SECONDS,
    RETURN,
    REVEAL,
    TAIL_SECONDS,
    Cue,
    Note,
    Phrase,
    encore_cues,
    phrase,
    section,
)
from .afterglow_voices import RATE, VOICES, kit, synthesize, voice
from .export import encode, page, pcm, publish, wav

__all__ = ["RATE", "VOICES", "arrange", "render", "voice"]
LENGTH = int(BAR * RATE)
END = MASTER_SECONDS + TAIL_SECONDS
EDITS = {
    "Master": ((0, MASTER_SECONDS),),
    "Social": ((0, 12), (36, 52), (110, 112)),
    "Encore": ((0, END),),
}
# Measured once on the complete source. Keep the same gain when a part drops out.
MASTER_GAIN = 10 ** (-0.74 / 20)
TAIL_GAIN = 0.87 / 0.914638
FADE = round(0.004 * RATE)
PARTS = ("Pluck", "Guitar", "Pads", "Bass", "Kit", "Hats")


def bars(edition: str) -> tuple[int, ...]:
    """Map the running bar to the original passage, keeping both splice boundaries.

    >>> [bars(edit)[10] * 2 for edit in ("Social", "Master")]
    [44, 20]
    >>> [bars("Social")[i] * 2 for i in (5, 6, 13, 14)]
    [10, 36, 50, 110]
    >>> bars("Encore")[56] * 2, bars("Encore")[-1] * 2
    (112, 158)
    """
    return tuple(i for start, end in EDITS[edition] for i in range(start // 2, end // 2))


def part(name: str) -> str:
    if name.endswith("hat"):
        return "Hats"
    if name in ("open", "muted"):
        return "Guitar"
    if name.endswith("pad"):
        return "Pads"
    return {"bass": "Bass", "pluck": "Pluck"}.get(name, "Kit")


# Sample offset, bank index, left and right amplitude, instrument group.
Hit = tuple[int, int, float, float, str]


@dataclass
class Arrangement:
    samples: list[np.ndarray] = field(default_factory=list)
    hits: list[list[Hit]] = field(default_factory=lambda: [[] for _ in range(END // 2)])

    def add(self, line: np.ndarray) -> tuple[int, float]:
        scale = max(1.0, float(np.max(np.abs(line))))
        self.samples.append(line / scale)
        return len(self.samples) - 1, scale

    def passage(self, cues: Iterable[Cue], *, tail: bool) -> None:
        kit_hit = kit(tail)
        cache = {}
        start, end = (BARS, len(self.hits)) if tail else (0, BARS)
        for cue in cues:
            sound = cue.sound
            name = sound.voice if isinstance(sound, Note) else sound
            # Every hat draws fresh noise. Echoes reuse the original pitched note.
            if sound not in cache or name.endswith("hat"):
                cache[sound] = self.add(
                    synthesize(sound) if isinstance(sound, Note) else kit_hit(name)
                )
            index, scale = cache[sound]
            angle = (cue.pan + 1) * math.pi / 4
            left, right = (cue.level * scale * f(angle) for f in (math.cos, math.sin))
            bar, offset = divmod(round(cue.at * RATE), LENGTH)
            bar += start
            if not start <= bar < end:
                raise ValueError("Keep each cue inside its passage.")
            while bar < end and offset + len(self.samples[index]) > 0:
                self.hits[bar].append((offset, index, left, right, part(name)))
                offset -= LENGTH
                bar += 1

    def player(self):
        """Add playable notes without changing any of the written cues."""
        pads = {}
        bank = [encode(pcm(line)) for line in self.samples]
        for name in VOICES:
            notes = {}
            kit_piece = part(name) in ("Kit", "Hats")
            for pitch in (60,) if kit_piece else (54, 58, 61, 63, 66, 70, 73, 78):
                if name == "bass":
                    pitch -= 24
                notes[pitch] = len(bank)
                bank.append(
                    encode(pcm(voice(name, pitch, 1.4 if name.endswith("pad") else 0.55)))
                )
            pads[name] = notes
        return {
            "rate": RATE,
            "bank": bank,
            "pads": pads,
            "parts": PARTS,
            "edits": {name: bars(name) for name in EDITS},
            "bars": [panel(i, hits) for i, hits in enumerate(self.hits)],
            "splice": FADE,
            "markers": {
                0: "Opening",
                REVEAL - 2 * int(BAR): "Breath",
                REVEAL: "Return",
                MASTER_SECONDS - 2 * int(BAR): "Closing",
                MASTER_SECONDS: "Bells",
                MASTER_SECONDS + RETURN: "Dance arpeggio",
                MASTER_SECONDS + FINAL_CHORD: "Final chord",
            },
        }


def panel(index, hits):
    moment = index * BAR
    if index < BARS:
        name = section(index).capitalize()
    elif moment < MASTER_SECONDS + RETURN:
        name = "Interlude"
    elif moment < MASTER_SECONDS + FINAL_CHORD:
        name = "Dance"
    else:
        name = "Final chord"
    return {
        "name": name,
        "hits": hits,
        "drive": 1.22 if index < BARS else 1.23,
        "gain": MASTER_GAIN if index < BARS else TAIL_GAIN,
        "fade": moment + BAR in (MASTER_SECONDS, END),
    }


def arrange(
    melodies: Mapping[int, Phrase] | None = None,
    *,
    dance: Mapping[int, tuple[int, ...]] | None = None,
) -> Arrangement:
    """Edit the master lead or supply sixteen chord indices for a dance bar.

    Dance bar zero starts at 2:00. The fourth index chooses the returning note.

    >>> higher = (*ARPEGGIO[:3], 3, *ARPEGGIO[4:])
    >>> def pitches(order):
    ...     return tuple(c.sound.pitch for c in encore_cues({0: order})
    ...                  if c.at in (RETURN + 0.375, RETURN + 0.5)
    ...                  and isinstance(c.sound, Note) and c.sound.voice == "pluck")
    >>> [pitches(order) for order in (ARPEGGIO, higher)]
    [(70, 77), (77, 77)]
    """
    for bar, pattern in (dance or {}).items():
        if type(bar) is not int or bar not in range(DANCE_BARS):
            raise ValueError(f"Choose a dance bar from 0 to {DANCE_BARS - 1}.")
        if (
            not isinstance(pattern, tuple)
            or len(pattern) != len(ARPEGGIO)
            or any(type(i) is not int or i not in range(4) for i in pattern)
        ):
            raise ValueError("Supply sixteen chord indices from 0 to 3 as a tuple.")
    edits = melodies or {}
    for bar, notes in edits.items():
        if (
            type(bar) is not int
            or bar not in range(BARS)
            or section(bar) not in ("verse", "chorus")
        ):
            raise ValueError("Choose a verse or chorus bar from the master.")
        if any(
            not 0 <= beat < 4 or type(midi) is not int or not 0 <= midi <= 127
            for beat, midi in notes
        ):
            raise ValueError("Choose a beat in [0, 4) and MIDI pitches from 0 to 127.")
    score = Arrangement()
    score.passage((cue for i in range(BARS) for cue in phrase(i, edits.get(i))), tail=False)
    score.passage(encore_cues(dance), tail=True)
    return score


def render(score: Arrangement, edition: str) -> np.ndarray:
    """Mix at the source position before splicing so a cut retains its release tails."""
    order = bars(edition)
    mix = np.zeros((len(order) * LENGTH, 2), np.float32)
    for i, index in enumerate(order):
        block = mix[i * LENGTH : (i + 1) * LENGTH]
        source = panel(index, score.hits[index])
        for offset, key, left, right, _ in source["hits"]:
            start = max(0, offset)
            line = score.samples[key][start - offset : LENGTH - offset]
            block[start : start + len(line)] += line[:, None] * (left, right)
        block[:] = np.tanh(block * source["drive"])
        if source["fade"]:
            block[-RATE:] *= np.linspace(1, 0, RATE)[:, None]
        if index < BARS:
            # The long cut went through a 16-bit carrier before the gain stage.
            block[:] = np.trunc(block * 32767) / 32768
        block *= source["gain"]
        if i and index != order[i - 1] + 1:
            mix[i * LENGTH - FADE : i * LENGTH] *= np.linspace(1, 0, FADE)[:, None]
            block[:FADE] *= np.linspace(0, 1, FADE)[:, None]
    return mix


def main():
    parser = argparse.ArgumentParser(
        description="Play the Super Reel arrangements and their instruments."
    )
    parser.add_argument("--wav", choices=EDITS, help="Render one original stereo edition.")
    args = parser.parse_args()
    score = arrange()
    if args.wav:
        target = Path(f"rehearsals/afterglow-{args.wav.lower()}.wav")
        content = wav(render(score, args.wav))
    else:
        target = Path("rehearsals/afterglow.html")
        content = page("afterglow", score.player())
    publish(target, content)
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
