"""One note early. Each take starts with a fresh copy of the melody."""

from collections.abc import Callable
from dataclasses import dataclass

THEME = (78, 73, 70, 68, 66, 70, 73, 77)
BPM = 120
RATE = 48_000
FPS = 24
STEPS_PER_BAR = 8  # Eighth notes in 4/4
if RATE * 30 % BPM or FPS * 30 % BPM:
    raise ValueError("Choose a tempo with whole samples and frames per eighth note.")
STEP_SAMPLES = RATE * 30 // BPM
STEP_FRAMES = FPS * 30 // BPM


def share(theme):
    take = list(theme)
    player = take
    return player


def rebind(theme):
    take = list(theme)
    player = take
    take = take[:-1]
    return player


def remove(theme):
    take = list(theme)
    player = take
    take.pop()
    return player


def restore(theme):
    take = list(theme)
    player = take
    take.pop()
    take[:] = theme
    return player


@dataclass(frozen=True)
class Scene:
    action: Callable
    bars: int
    title: str
    caption: str


SCENES = (
    Scene(share, 4, "Two names, one list", "Both names point to the same eight notes."),
    Scene(
        rebind,
        4,
        "Give take a new list",
        "The player still has the original eight notes.",
    ),
    Scene(
        remove,
        7,
        "Remove the last note",
        "The player repeats every seven eighth notes.",
    ),
    Scene(
        restore, 3, "Bring the note back", "Slice assignment restores the shared list."
    ),
)


@dataclass(frozen=True)
class Cue:
    step: int
    scene: Scene
    local: int
    notes: tuple[int, ...]

    @property
    def index(self):
        return self.local % len(self.notes)

    @property
    def pitch(self):
        return self.notes[self.index]


def plan(theme=THEME):
    """Snapshot each result before advancing the player.

    >>> cues = plan()
    >>> cues[32 + 7].pitch, cues[64 + 7].pitch
    (77, 78)
    >>> cues[64 + 8].index  # The next bar starts on the second note.
    1
    """
    if type(theme) not in (tuple, list) or len(theme) != STEPS_PER_BAR:
        raise ValueError("Use a list or tuple of eight ordered notes.")
    theme = tuple(theme)
    if any(type(n) is not int or not 36 <= n <= 96 for n in theme):
        raise ValueError("Use eight integer MIDI pitches from 36 through 96.")
    cues = []
    for scene in SCENES:
        notes = tuple(scene.action(theme))
        for local in range(scene.bars * STEPS_PER_BAR):
            cues.append(Cue(len(cues), scene, local, notes))
    return tuple(cues)
