"""Turn the reference film's cues into a score you can stop and inspect."""

from inspect import getsource

from .reference.lesson import RATE, STEP_SAMPLES, STEPS_PER_BAR, plan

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

    return {
        "rate": RATE,
        "samples": STEP_SAMPLES,
        "events": list(transcript(cues)),
        "scenes": scenes,
    }, mix(cues)
