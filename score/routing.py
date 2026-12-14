"""Compile a playable comparison of one handler, every subscriber and a shared rule."""

import re
from inspect import getsource
from itertools import product
from pathlib import Path

import numpy as np

from .band import event, kit, percussion
from .export import encode, page, pcm, publish
from .reference.instruments import saw_bass
from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import CHORDS, tone


def available(section, pads, bar):
    if section == "Verse":
        yield "bass"
    if pads == "Both bars" or (pads == "Bar 2 only" and bar == 2):
        yield "pad"


def chain(parts):
    first = next(parts, None)
    return (first,) if first else ()


def observer(parts):
    return tuple(parts)


def mediator(parts):
    voices = tuple(parts)
    if "bass" in voices and "pad" in voices:
        return "bass", "upper"
    return voices


def interpret(score):
    group = re.fullmatch(r"([135.]{0,6})\(([135.]{1,4})\)2([135.]{0,6})", score)
    if not group:
        raise ValueError("Repeat one group of notes or rests twice.")
    start, body, end = group.groups()
    phrase = start + body * 2 + end
    if len(phrase) != 8:
        raise ValueError("Write eight eighths after expanding the group.")
    return phrase


def arrange(phrase, fill):
    return phrase[:6] + fill(phrase[6:])


def walk(phrase, mode):
    tape = iter(enumerate(phrase))
    if mode == "Preview takes one":
        next(tape)
    yield from tape
    if mode != "Reuse spent reader":
        tape = iter(enumerate(phrase))
    for step, note in tape:
        yield 8 + step, note


def visit(events, transform):
    return [(step, transform(step, note)) for step, note in events]


def lift(step, pitch):
    return pitch + 12 if step >= 8 else pitch


def delayed(step):
    return step + 0.5 if step % 2 else step


def command(plan, edit):
    return plan | edit


def remember(plan):
    return plan.copy()


ROUTES = {"Chain": chain, "Observer": observer, "Mediator": mediator}
CONTROLS = {
    "route": tuple(ROUTES),
    "section": ("Verse", "Break"),
    "pads": ("Both bars", "Bar 2 only", "Off"),
    "score": ("(1.35)2", "1.(35)2.1"),
    "fill": ("Written ending", "Fifth to root"),
    "reader": ("Fresh each bar", "Preview takes one", "Reuse spent reader"),
    "visitor": ("Written register", "Lift bar 2"),
    "timing": ("Straight", "Delay offbeats"),
}


def destinations(route, section, pads):
    """A late pad hears only the second pass. The bass keeps its place.

    >>> destinations("Observer", "Verse", "Bar 2 only")
    [('bass',), ('bass', 'pad')]
    >>> destinations("Mediator", "Verse", "Bar 2 only")
    [('bass',), ('bass', 'upper')]
    >>> destinations("Chain", "Break", "Bar 2 only")
    [(), ('pad',)]
    """
    return [ROUTES[route](available(section, pads, bar)) for bar in (1, 2)]


DEGREES = ({"1": 0, "3": 4, "5": 7}, {"1": 0, "3": 3, "5": 7})


def sequence(score, fill, reader, visitor, timing):
    """Return the expanded score, consumed positions and playable note starts."""
    hook = (lambda _: "51") if fill == "Fifth to root" else (lambda end: end)
    phrase = arrange(interpret(score), hook)
    walked = dict(walk(phrase, reader))
    notes = (
        (step, CHORDS[step // 8][0] + DEGREES[step // 8][token])
        for step, token in walked.items()
        if token != "."
    )
    transform = lift if visitor == "Lift bar 2" else (lambda _, pitch: pitch)
    onset = delayed if timing == "Delay offbeats" else (lambda step: step)
    positions = dict(visit(notes, transform))
    return [(walked.get(i, "×"), positions.get(i), onset(i)) for i in range(16)]


def table(keys, fn):
    return {
        "|".join(values): fn(*values)
        for values in product(*(CONTROLS[key] for key in keys))
    }


def studio():
    bank = kit()
    bars = []
    for i, (_, chord) in enumerate(CHORDS[:2]):
        key = f"bed-{i}"
        bank[key] = sum(tone(n, 1.98, 0.07, 1.4, 0.22) for n in chord)
        bars.append(
            {
                "name": ("F♯maj9", "D♯m9")[i],
                "guitar": [],
                "plucks": [],
                "edges": [step * STEP_SAMPLES for step in range(9)],
                "bed": [event(0, key, 0.105, -0.35)],
                "drums": list(percussion(49 + i)),
            }
        )
    phrases = table(("score", "fill", "reader", "visitor", "timing"), sequence)
    pitches = {pitch for row in phrases.values() for _, pitch, _ in row if pitch}
    sounds = {}
    for pitch in sorted(pitches):
        key = f"bass-{pitch}"
        bank[key] = saw_bass(pitch, 0.21)
        sounds[key] = event(0, key, 0.24, -0.08)
    for pitch in sorted(pitches | {n + 12 for n in pitches}):
        key = f"pad-{pitch}"
        bank[key] = sum(tone(pitch, 0.54, 0.024, 4, 0.48, d) for d in (-0.003, 0.003))
        sounds[key] = event(0, key, 0.213, 0.38)
    code = {
        **{name: getsource(fn) for name, fn in ROUTES.items()},
        "section": getsource(available),
        "score": getsource(interpret),
        "fill": getsource(arrange),
        "reader": getsource(walk),
        "visitor": getsource(visit) + "\n" + getsource(lift),
        "timing": getsource(delayed),
        "edit": getsource(command),
        "save": getsource(remember),
    }
    return {
        "rate": RATE,
        "meter": (4, 4),
        "form": [(1, "Fill")],
        "patterns": [],
        "gains": {"guitar": [], "pluck": []},
        "rules": {},
        "drive": 1.15,
        "bars": bars,
        "bank": {key: encode(pcm(w / np.max(np.abs(w)))) for key, w in bank.items()},
        "sounds": sounds,
        "choices": CONTROLS,
        "phrases": phrases,
        "routes": table(("route", "section", "pads"), destinations),
        "code": code,
    }


if __name__ == "__main__":
    target = Path("rehearsals/routing.html")
    publish(target, page("routing", studio()))
    print(target.resolve().as_uri())
