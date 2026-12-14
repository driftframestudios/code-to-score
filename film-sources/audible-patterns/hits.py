"""Did the hit land? One local player owns the score for one repeating bar."""

from dataclasses import dataclass
from enum import Enum, auto


def add(score, key, sound):
    """A retry returns the beat already assigned to this command.

    >>> score = {}
    >>> add(score, "K7", "snare")
    2
    >>> add(score, "K7", "snare")
    2
    >>> add(score, "K8", "snare")
    4
    >>> score
    {'K7': ('snare', 2), 'K8': ('snare', 4)}
    """
    if key in score:
        old, beat = score[key]
        if old != sound:
            raise ValueError(key)
        return beat
    if len(score) == 2:
        raise OverflowError("Bar full")
    beat = (2, 4)[len(score)]
    score[key] = (sound, beat)
    return beat


class Scene(Enum):
    FIRST = auto()
    LOST = auto()
    DOUBLE = auto()
    RESET = auto()
    SAVE = auto()
    TIMEOUT = auto()
    REPLAY = auto()
    CONFLICT = auto()
    PREDICT = auto()
    SECOND = auto()
    FULL = auto()
    RESULT = auto()


@dataclass(frozen=True)
class Take:
    """Two bars of playback after a single operation or pause."""

    scene: Scene
    beats: tuple[int, ...]
    records: tuple[tuple[str, tuple[str, int]], ...] = ()
    reply: int | None = None


def plan() -> tuple[Take, ...]:
    hits = []
    hits.append("snare")
    first = tuple(beat for beat, _ in zip((2, 4), hits))
    hits.append("snare")
    double = tuple(beat for beat, _ in zip((2, 4), hits))
    takes = [
        Take(Scene.FIRST, first),
        Take(Scene.LOST, first),
        Take(Scene.DOUBLE, double),
    ]
    score = {}

    def capture(scene, reply=None):
        beats = tuple(beat for sound, beat in score.values() if sound == "snare")
        takes.append(Take(scene, beats, tuple(score.items()), reply))

    capture(Scene.RESET)
    add(score, "K7", "snare")
    capture(Scene.SAVE)
    capture(Scene.TIMEOUT)
    capture(Scene.REPLAY, add(score, "K7", "snare"))
    try:
        add(score, "K7", "clap")
    except ValueError:
        capture(Scene.CONFLICT)
    capture(Scene.PREDICT)
    capture(Scene.SECOND, add(score, "K8", "snare"))
    capture(Scene.FULL, add(score, "K7", "snare"))
    capture(Scene.RESULT)
    return tuple(takes)
