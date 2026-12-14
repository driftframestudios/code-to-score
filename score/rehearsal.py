"""Turn the reference film's cues into a score you can stop and inspect."""

from bisect import bisect_right
from inspect import getsource
from operator import itemgetter

from .reference.lesson import (
    FPS,
    RATE,
    STEP_FRAMES,
    STEP_SAMPLES,
    STEPS_PER_BAR,
    plan,
    remove,
)

NAMES = ("C", "C♯", "D", "D♯", "E", "E♯", "F♯", "G", "G♯", "A", "A♯", "B")


def transcript(cues=None):
    """Give each frame of the player a single source for pitch and pulse.

    >>> take = list(transcript())
    >>> [(take[i]['index'], take[i]['slot'], take[i]['note']) for i in (39, 71, 72, 127)]
    [(7, 7, 'E♯'), (0, 7, 'F♯'), (1, 0, 'C♯'), (7, 7, 'E♯')]
    """
    if cues is None:
        cues = plan()
    for cue in cues:
        bar, slot = divmod(cue.step, STEPS_PER_BAR)
        yield {
            "sample": cue.step * STEP_SAMPLES,
            "bar": bar + 1,
            "slot": slot,
            "action": cue.scene.action.__name__,
            "index": cue.index,
            "pitch": cue.pitch,
            "note": NAMES[cue.pitch % 12],
        }


def repeat_frames(cues, events):
    """Use the film clock to find the sounding event on each side of the first wrap."""
    first = next(c for c in cues if c.scene.action is remove and c.local and c.index == 0)
    boundary = first.step * STEP_FRAMES
    for frame in (boundary - 1, boundary):
        sample = frame * RATE // FPS
        event = bisect_right(events, sample, key=itemgetter("sample")) - 1
        yield {"frame": frame, "sample": sample, "event": event}


def lesson():
    from .reference.music import mix

    cues = plan()
    scenes = {}
    for cue in cues:
        if cue.local == 0:
            scene = cue.scene
            scenes[scene.action.__name__] = {
                "title": scene.title,
                "caption": scene.caption,
                "source": getsource(scene.action).strip(),
                "notes": [NAMES[n % 12] for n in cue.notes],
                "step": cue.step,
            }

    events = list(transcript(cues))
    return {
        "rate": RATE,
        "samples": STEP_SAMPLES,
        "events": events,
        "stills": list(repeat_frames(cues, events)),
        "scenes": scenes,
    }, mix(cues)
