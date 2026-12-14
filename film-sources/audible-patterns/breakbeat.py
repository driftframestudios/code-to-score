"""The onset comes from order.py. Each repeat calls the same delay again.

>>> roll(600)
(600, 700, 800, 900)
>>> roll(500)
(500, 600, 700, 800)
"""

from dataclasses import dataclass
from functools import lru_cache

from order import Scene, delay

BAR = 2000
PARTS = ("Kick", "Snare", "Hi-hat")


def roll(ms):
    hits = [ms]
    for _ in range(3):
        ms = delay(ms)
        hits.append(ms)
    return tuple(hits)


@dataclass(frozen=True)
class Hit:
    ms: int
    part: str
    gain: float
    edited: bool = False


@dataclass(frozen=True)
class Passage:
    part: str
    section: str
    repeats: int = 1


# A comparison repeats the whole two-bar phrase, including its pickup.
INTRO = Passage("Snare", "intro")
VERSE = Passage("Snare", "verse")
BRIDGE = Passage("Kick", "bridge")
CHORUS = Passage("Hi-hat", "chorus", 3)
OUTRO = Passage("Snare", "outro", 4)
SCORE = {
    "raw": INTRO,
    "snap": INTRO,
    "delay": Passage("Snare", "lift"),
    "first": VERSE,
    "reverse": VERSE,
    "compare": Passage("Snare", "lift"),
    "pipeline": Passage("Kick", "intro"),
    "forward": BRIDGE,
    "back": BRIDGE,
    "edge": Passage("Hi-hat", "lift"),
    "half": Passage("Hi-hat", "intro"),
    "second": CHORUS,
    "cross": CHORUS,
    "difference": Passage("Hi-hat", "lift", 3),
    "return": OUTRO,
    "finish": OUTRO,
}


@lru_cache
def hits(scene: Scene, bar: int):
    part = SCORE[scene.name]
    quiet = part.section == "intro"
    schedule = []
    for ms in (0, 875, 1250, 1625):
        if ms == 875 and (quiet or part.part == "Kick"):
            continue
        if ms == 1625 and (quiet or not bar):
            continue
        schedule.append(Hit(ms, "Kick", 0.36 if ms == 0 else 0.26))
    if part.part != "Snare":
        schedule.append(Hit(500, "Snare", 0.225))
    schedule.append(Hit(1500, "Snare", 0.23))
    if not quiet:
        schedule.append(Hit(1375, "Snare", 0.062))
        if bar:
            for ms, gain in zip(
                (1750, 1813, 1875, 1938), (0.065, 0.08, 0.11, 0.14), strict=True
            ):
                schedule.append(Hit(ms, "Snare", gain))
    for ms in range(0, BAR, 250 if quiet else 125):
        if part.part == "Hi-hat" and 375 <= ms <= 1000:
            continue
        schedule.append(Hit(ms, "Hi-hat", 0.082 if ms % 500 == 250 else 0.035))
    for i, ms in enumerate(roll(scene.onset)[: part.repeats]):
        gain = {"Kick": 0.36, "Snare": 0.29, "Hi-hat": 0.21}[part.part]
        schedule.append(Hit(ms, part.part, gain * (1, 0.44, 0.55, 0.7)[i], True))
    return tuple(sorted(schedule, key=lambda hit: hit.ms))
