"""Build two-bar arrangements from the same motif and four Python operations."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, replace
from functools import partial
from inspect import getsource
from pathlib import Path

import numpy as np

from . import note as editor
from .accompaniment import Attack
from .band import backing, event, kit, percussion
from .compose import Passage, combine
from .export import encode, page, pcm, publish
from .motifs import pick
from .reference.instruments import glass, string
from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import CHORDS, tone
from .window_seat import RULES, compile_rule

MOTIFS = ("tide", "reply", "theme")


@dataclass(frozen=True, slots=True)
class Note(Attack):
    lane: str = "answer"


@dataclass(frozen=True, slots=True)
class Group:
    children: tuple[Passage | Group, ...]
    parallel: bool = False


def compose(node):
    if isinstance(node, Passage):
        return node
    parts = (compose(child) for child in node.children)
    return combine(parts, node.parallel)


def visit(node, transform):
    if isinstance(node, Passage):
        return replace(node, notes=tuple(map(transform, node.notes)))
    parts = tuple(visit(child, transform) for child in node.children)
    return replace(node, children=parts)


def transpose(note, semitones):
    if note.lane == "answer":
        return replace(note, pitch=note.pitch + semitones)
    return note


def instrument(name, pitch):
    """Build a wave with its envelope, gain and stereo sends."""
    if name == "glass":
        wave = glass(pitch, False)
        return wave, [(0, 0.18, 0.30), (1.5, 0.043, -0.62)]
    if name == "guitar":
        wave = string(pitch, False)
        return wave, [(0, 0.21, -0.32)]
    if name == "keys":
        wave = tone(pitch, 1.45, 0.032, 3, 0.45)
        return wave, [(0, 0.14, 0), (1, 0.036, 0.75)]
    raise ValueError("Choose glass, guitar or keys.")


def schedule(switch_first):
    """The earlier insertion wins a tie. The later hit gets the echo either way.

    >>> list(schedule(switch_first=True))
    [(3, 'echo'), (7, 'echo')]
    >>> list(schedule(switch_first=False))
    [(3, 'dry'), (7, 'echo')]
    """
    actions = [(3, "switch"), (3, "hit"), (7, "hit")]
    if not switch_first:
        actions[0], actions[1] = actions[1], actions[0]
    queue = []
    for serial, (slot, action) in enumerate(actions):
        heapq.heappush(queue, (slot, serial, action))
    sound = "dry"
    while queue:
        slot, _, action = heapq.heappop(queue)
        if action == "switch":
            sound = "echo"
        else:
            yield slot, sound


# The first option is the starter. The same keys admit requests and build controls.
OPERATIONS = {
    "Composite": ("Sequence", "Parallel"),
    "Visitor": ("Octave down", "Unison", "Fifth up"),
    "Factory": ("Glass", "Guitar", "Keys"),
    "heapq": ("Switch first", "Hit first"),
}


def phrase(name, lane, voice):
    slots = pick(name).slots
    if len(slots) != 8 or any(len(chord) > 1 for chord in slots):
        raise ValueError("Use eight steps with at most one note per step.")
    hits = tuple(
        Note(slot, voice, pitch, lane=lane)
        for slot, chord in enumerate(slots)
        for pitch in chord
    )
    return Passage(8, hits)


def build(motif, operation, option, *, answer_motif=None):
    """Compile a reviewed recipe. The call and answer use independent occurrences.

    Detach Reply before switching the guitar to Theme. The first glass note
    stays on eighth 1 while the guitar takes over the downbeat.

    >>> duet = build("theme", "Composite", "Parallel", answer_motif="reply")
    >>> duet.steps, [(n.step, n.pitch) for n in duet.notes if n.lane == "answer"]
    (8, [(1, 73), (4, 78), (7, 70)])
    >>> duet.notes[0].lane, duet.notes[0].pitch
    ('call', 78)
    """
    if motif not in MOTIFS or option not in OPERATIONS.get(operation, ()):
        raise ValueError("Choose a named motif and a setting for this pattern.")
    if answer_motif is not None and (answer_motif not in MOTIFS or operation == "heapq"):
        raise ValueError("Choose an independent motif for a pitched answer.")
    call = phrase(motif, "call", "guitar")
    if operation == "heapq":
        hits = schedule(option == "Switch first")
        answer = Passage(8, tuple(Note(slot, sound, 38) for slot, sound in hits))
    else:
        voice = option.lower() if operation == "Factory" else "glass"
        answer = phrase(answer_motif or motif, "answer", voice)
    # Only a pair of single-bar leaves enters this builder. Each slot holds one attack.
    tree = Group((call, answer), parallel=option == "Parallel")
    if operation == "Visitor":
        shift = {"Octave down": -12, "Unison": 0, "Fifth up": 7}[option]
        tree = visit(tree, partial(transpose, semitones=shift))
    return compose(tree)


def _passage(song):
    rows = {"call": [None] * 16, "answer": [None] * 16}
    for note in song.notes:
        key = note.voice if note.voice in ("dry", "echo") else f"{note.voice}-{note.pitch}"
        rows[note.lane][note.step] = key
    return {**rows, "steps": song.steps}


def _sounds(bank, keys):
    sounds = {}
    for key in sorted(keys):
        name, pitch = key.split("-")
        wave, sends = instrument(name, int(pitch))
        bank[key] = wave
        sounds[key] = [event(offset, key, gain, pan) for offset, gain, pan in sends]
    sounds["dry"] = [event(0, "snare", 0.31)]
    sounds["echo"] = [
        *sounds["dry"],
        event(1, "snare", 0.17, -0.68),
        event(1.5, "snare", 0.08, 0.64),
    ]
    return sounds


def studio():
    """Export the Python outcomes. Browser edits only select and overlay these events."""
    bank = kit()
    bars = []
    for i, (root, chord) in enumerate(CHORDS[:2]):
        bars.append(
            {
                "name": ("F♯maj9", "D♯m9")[i],
                "edges": [j * STEP_SAMPLES for j in range(9)],
                "guitar": [],
                "plucks": [],
                "bed": list(backing(i + 49, root, chord, chord, bank)),
                "drums": [hit for hit in percussion(i + 49) if hit[1] != "snare"],
            }
        )
    recipes = {
        motif: {
            op: {opt: _passage(build(motif, op, opt)) for opt in options}
            for op, options in OPERATIONS.items()
        }
        for motif in MOTIFS
    }
    keys = {
        key
        for collection in recipes.values()
        for settings in collection.values()
        for song in settings.values()
        for key in song["call"] + song["answer"]
        if key and "-" in key
    }
    edits = {key: editor.choices(key) for key in sorted(keys | {"dry", "echo"})}
    keys.update(
        choice["key"] for rows in edits.values() for choice in rows if "-" in choice["key"]
    )
    sounds = _sounds(bank, keys)
    return {
        "rate": RATE,
        "drive": 1.15,
        "meter": (4, 4),
        "form": [(1, "Pattern studio")],
        "rules": {key: compile_rule(rule) for key, rule in RULES.items()},
        "patterns": [],
        "gains": {"guitar": [], "pluck": []},
        "bars": bars,
        "bank": {
            key: encode(pcm(wave / np.max(np.abs(wave)))) for key, wave in bank.items()
        },
        "sounds": sounds,
        "edits": edits,
        "suggestions": {
            shift: editor.suggestions(shift)
            for shift in range(-editor.LIMIT, editor.LIMIT + 1)
        },
        "handlers": {
            fn.__name__: editor.source(fn) for fn in (editor.transpose, editor.snare)
        },
        "recipes": recipes,
        "sources": {
            "Composite": getsource(compose) + "\n" + getsource(combine),
            "Visitor": getsource(transpose) + "\n" + getsource(visit),
            "Factory": getsource(instrument),
            "heapq": getsource(schedule),
        },
    }


def main():
    target = Path("rehearsals/patterns.html")
    publish(target, page("patterns", studio()))
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
