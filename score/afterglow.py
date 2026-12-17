"""Super Reel by Driftframe Studios, Apache-2.0. See afterglow.md and reference/LICENSE.

Adapted from score.py and score_editions.py. Store each sound once, carry sounding
tails into the next bar, and share one instrument bank across all songs.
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
from .afterglow_songs import SONGS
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


def bar_frames(edition: str) -> int:
    """Use one integer sample clock from cue placement through the player.

    >>> bar_frames("Encore"), bar_frames("Folded Light")
    (96000, 72000)
    """
    if edition in EDITS:
        return LENGTH
    frames, remainder = divmod(RATE * 240, SONGS[edition].bpm)
    if remainder or frames % 16 or frames < RATE:
        raise ValueError(
            "Choose a 4/4 tempo with whole sixteenths in samples and a bar of at least a second."
        )
    return frames


def song_ranges() -> dict[str, range]:
    start = END // 2
    positions = {}
    for title, song in SONGS.items():
        positions[title] = range(start, start + song.bars)
        start += song.bars
    return positions


SONG_BARS = song_ranges()
TOTAL_BARS = max(span.stop for span in SONG_BARS.values())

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
    if edition in SONG_BARS:
        return tuple(SONG_BARS[edition])
    return tuple(i for start, end in EDITS[edition] for i in range(start // 2, end // 2))


def part(name: str) -> str:
    if name.endswith("hat"):
        return "Hats"
    if name in ("open", "muted"):
        return "Guitar"
    if name.endswith("pad") or name == "wobble":
        return "Pads"
    return {
        "bass": "Bass",
        "pluck": "Pluck",
        "bell": "Pluck",
        "felt": "Pluck",
        "glide": "Bass",
    }.get(name, "Kit")


# Sample offset, bank index, left and right amplitude, instrument group.
Hit = tuple[int, int, float, float, str]


@dataclass
class Arrangement:
    samples: list[np.ndarray] = field(default_factory=list)
    hits: list[list[Hit]] = field(default_factory=lambda: [[] for _ in range(TOTAL_BARS)])

    pitched: dict[Note, tuple[int, float]] = field(default_factory=dict)

    def add(self, line: np.ndarray) -> tuple[int, float]:
        scale = max(1.0, float(np.max(np.abs(line))))
        self.samples.append(line / scale)
        return len(self.samples) - 1, scale

    def passage(self, cues: Iterable[Cue], *, tail: bool, song: str | None = None) -> None:
        length = bar_frames(song) if song else LENGTH
        kit_hit = kit(tail)
        cache = {}
        start, end = (BARS, END // 2) if tail else (0, BARS)
        if song:
            start, end = SONG_BARS[song].start, SONG_BARS[song].stop
        for cue in cues:
            sound = cue.sound
            name = sound.voice if isinstance(sound, Note) else sound
            # Preserve the original hat sequence. New songs reuse one kit per score.
            if isinstance(sound, Note):
                if sound not in self.pitched:
                    self.pitched[sound] = self.add(synthesize(sound))
                index, scale = self.pitched[sound]
            else:
                if name not in cache or (not song and name.endswith("hat")):
                    cache[name] = self.add(kit_hit(name))
                index, scale = cache[name]
            angle = (cue.pan + 1) * math.pi / 4
            left, right = (cue.level * scale * f(angle) for f in (math.cos, math.sin))
            bar, offset = divmod(round(cue.at * RATE), length)
            bar += start
            if not start <= bar < end:
                raise ValueError("Keep each cue inside its passage.")
            while bar < end and offset + len(self.samples[index]) > 0:
                self.hits[bar].append((offset, index, left, right, part(name)))
                offset -= length
                bar += 1

    def player(self):
        """Add playable notes without changing any of the written cues."""
        bank = [encode(pcm(line)) for line in self.samples]
        pads = {}
        keys = {
            "Encore": (54, 58, 61, 63, 66, 70, 73, 78),
            **{k: s.pads for k, s in SONGS.items()},
        }
        pitches = sorted({p for scale in keys.values() for p in scale})
        for name in VOICES:
            notes = {}
            for pitch in (60,) if part(name) in ("Kit", "Hats") else pitches:
                if name == "bass":
                    pitch -= 24
                seconds = 1.4 if name.endswith("pad") else 0.55
                if name == "felt":
                    seconds = 0.94
                    written = self.pitched.get(Note("felt", pitch, seconds))
                    if written:
                        notes[pitch] = written[0]
                        continue
                notes[pitch] = len(bank)
                bank.append(encode(pcm(voice(name, pitch, seconds))))
            pads[name] = notes
        return {
            "rate": RATE,
            "bank": bank,
            "pads": pads,
            "parts": PARTS,
            "edits": {name: bars(name) for name in keys},
            "keys": keys,
            "barFrames": {name: bar_frames(name) for name in keys},
            "titles": {
                "Encore": ["F♯ major", "Dance pop"],
                **{k: [s.key, s.style] for k, s in SONGS.items()},
            },
            "bars": [panel(i, hits) for i, hits in enumerate(self.hits)],
            "splice": FADE,
            "markers": {
                0: "Opening",
                REVEAL // int(BAR) - 2: "Breath",
                REVEAL // int(BAR): "Return",
                BARS - 2: "Closing",
                BARS: "Bells",
                BARS + RETURN // int(BAR): "Dance arpeggio",
                BARS + FINAL_CHORD // int(BAR): "Final chord",
                **{
                    SONG_BARS[name].start + i: label
                    for name, song in SONGS.items()
                    for i, label in song.markers
                },
            },
        }


def panel(index, hits):
    moment = index * BAR
    for title, positions in SONG_BARS.items():
        if index in positions:
            marker = next(
                label
                for at, label in reversed(SONGS[title].markers)
                if index - positions.start >= at
            )
            return {
                "name": marker,
                "hits": hits,
                "drive": 1.28,
                "gain": SONGS[title].gain,
                "fade": index == positions.stop - 1,
            }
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
    for title, song in SONGS.items():
        score.passage(song.cues(), tail=song.dance_kit, song=title)
    return score


def render(score: Arrangement, edition: str) -> np.ndarray:
    """Mix at the source position before splicing so a cut retains its release tails."""
    order = bars(edition)
    length = bar_frames(edition)
    mix = np.zeros((len(order) * length, 2), np.float32)
    for i, index in enumerate(order):
        block = mix[i * length : (i + 1) * length]
        source = panel(index, score.hits[index])
        for offset, key, left, right, _ in source["hits"]:
            start = max(0, offset)
            line = score.samples[key][start - offset : length - offset]
            block[start : start + len(line)] += line[:, None] * (left, right)
        block[:] = np.tanh(block * source["drive"])
        if source["fade"]:
            block[-RATE:] *= np.linspace(1, 0, RATE)[:, None]
        if index < BARS:
            # The long cut went through a 16-bit carrier before the gain stage.
            block[:] = np.trunc(block * 32767) / 32768
        block *= source["gain"]
        if i and index != order[i - 1] + 1:
            mix[i * length - FADE : i * length] *= np.linspace(1, 0, FADE)[:, None]
            block[:FADE] *= np.linspace(0, 1, FADE)[:, None]
    return mix


def main():
    parser = argparse.ArgumentParser(
        description="Play the Afterglow arrangements and their instruments."
    )
    parser.add_argument(
        "--wav", choices=(*EDITS, *SONGS), help="Render one song or reference edit."
    )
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
