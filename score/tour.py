"""Render six matched listening pairs and the foreground attacks for their camera."""

from base64 import b64decode
from pathlib import Path

import numpy as np

from . import afterglow, stream, tape_parts
from .afterglow_cues import ARPEGGIO, RETURN, Note, dance_bar
from .afterglow_voices import voice
from .arrangement import render, samples
from .band import instruments, kit
from .export import RATE, encode, page, pcm, publish
from .reference.duet import PLUCKS, earlier
from .reference.instruments import string
from .window_seat import harmony

NAMES = ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")


def label(midi):
    if midi == 0:
        return "Snare"
    return "E♯" if midi in (77, 89) else NAMES[midi % 12]


def take(line, audio, notes, gain=1):
    """Use a short release at the cut and the same gain for both takes."""
    clip = audio * gain
    start, end = RATE // 250, RATE // 100
    clip[:start] *= np.linspace(0, 1, start)[:, None]
    clip[-end:] *= np.linspace(1, 0, end)[:, None]
    return {
        "audio": encode(pcm(clip)),
        "duration": len(audio) / RATE,
        "line": line,
        "notes": [{"at": at, "label": label(n)} for at, n in notes],
    }


def duet():
    data, bank = instruments()
    bar = data["bars"][8]
    source = samples(bank)
    for slots in (PLUCKS, earlier(PLUCKS)):
        rhythm = {**data["patterns"][4], "plucks": slots}
        audio = render({**data, "bars": [bar], "patterns": [rhythm]}, source)
        notes = zip((bar["edges"][s] / RATE for s in slots), harmony(9)[3])
        yield take(f"plucks = {slots}", audio, notes)


def add(bus, at, wave, gain, pan=0):
    start = round(at * RATE)
    chunk = bus[start : start + len(wave)]
    chunk += wave[: len(chunk), None] * gain * np.sqrt([1 - pan, 1 + pan])


def windows():
    tape = "GBEDBAGBDEGA"
    pitch = {"G": 67, "B": 71, "E": 76, "D": 74}
    for i in (0, 6):
        clip = tape[i : i + 4]
        yield tape_parts.phrase(clip, f"tape[{i}:{i + 4}]", [pitch[n] for n in clip], 500)


def film(choices, seconds, chord):
    """Keep the film's Python decision and write a short backing under its part."""
    backing = np.zeros((seconds * RATE, 2), dtype=np.float32)
    drums = kit()
    for i, n in enumerate(chord):
        add(backing, 0, voice("pad", n, seconds), 0.064, 0.4 * i - 0.6)
    for i in range(2 * seconds):
        at = i / 2
        add(backing, at, drums["kick"], 0.27 if i % 2 == 0 else 0.1)
        add(backing, at + 0.25, drums["brush"], 0.055, 0.48)
        bass = chord[0] - 12 + (7 if i % 4 == 3 else 0)
        add(backing, at, voice("bass", bass, 0.36), 0.18)
        add(backing, at + 0.125, voice("muted", chord[i % 4], 0.32), 0.11, -0.54)
    for choice in choices:
        audio = backing.copy()
        for ms, n, *accent in choice["notes"]:
            if n:
                level = 0.32 if accent == [2] else 0.235
                add(audio, ms / 1000, string(n, False), level, 0.21)
                add(audio, ms / 1000, voice("pluck", n, 0.5), level / 2, -0.27)
            else:
                add(audio, ms / 1000, drums["snare"], 0.33)
        notes = ((ms / 1000, n) for ms, n, *_ in choice["notes"])
        yield take(choice["line"], np.tanh(audio), notes)


def streamed():
    """Use the recorded arrival simulation and the same mix as First note in."""
    data = stream.studio()
    bank = {k: b64decode(v) for k, v in data["bank"].items()}
    silent = {"guitar": (), "plucks": ()}
    bed = render({**data, "patterns": [silent], "gains": {}}, bank) * 0.67
    for last in (3400, 3401):
        trace = stream.replay(stream.recording(last))
        audio = bed.copy()
        notes = [(ms / 1000, n) for ms, n in zip(trace["stream"], trace["notes"])]
        for at, n in notes:
            wave = np.frombuffer(bank[str(n)], "<i2") / 32767
            add(audio, at, wave, 0.28)
        yield take(f"replay(recording({last}))", audio, notes, gain=1.28)


def figure(fourth):
    """Raise the fourth pluck while keeping its neighbor on the same chord tone.

    >>> def played(i): return direct(dance_bar(0, figure(i) * 2))[3:5]
    >>> played(1), played(3)
    ([(0.375, 70), (0.5, 77)], [(0.375, 77), (0.5, 77)])
    """
    return (*ARPEGGIO[:3], fourth, *ARPEGGIO[4:8])


def direct(cues):
    """Trace direct plucks on the sixteenth grid. Echoes land 188 ms later."""
    return [
        (cue.at - RETURN, cue.sound.pitch)
        for cue in cues
        if isinstance(cue.sound, Note)
        and cue.sound.voice == "pluck"
        and (cue.at * 8).is_integer()
    ]


def encore():
    for fourth in (1, 3):
        pattern = figure(fourth)
        cues = tuple(dance_bar(0, pattern * 2))
        score = afterglow.Arrangement()
        score.passage(cues, tail=True)
        # Mix just the opening dance bar, keeping the kit, echoes and stereo image.
        index = afterglow.BARS + round(RETURN / afterglow.BAR)
        block = afterglow.panel(index, score.hits[index])
        audio = np.zeros((afterglow.LENGTH, 2), dtype=np.float32)
        for offset, key, left, right, _ in block["hits"]:
            wave = score.samples[key][: len(audio) - offset]
            audio[offset : offset + len(wave)] += wave[:, None] * (left, right)
        audio = np.tanh(audio * block["drive"]) * block["gain"]
        yield take(f"figure = {pattern}", audio, direct(cues), gain=0.54)


def studio():
    roll = tape_parts.timing("")["breakbeat"]
    pairing = tape_parts.iteration()["pairing"]
    _, strict, _, defaulted = pairing["choices"]
    scenes = {
        "duet": duet(),
        "ending": film(windows(), 2, (52, 55, 59, 62)),
        "order": film(roll["choices"], roll["span"] // 1000, (47, 54, 57, 62)),
        "pairing": film((strict, defaulted), pairing["span"] // 1000, (53, 57, 60, 64)),
        "stream": streamed(),
        "encore": encore(),
    }
    return {
        "rate": RATE,
        "scenes": [{"id": k, "takes": list(takes)} for k, takes in scenes.items()],
    }


if __name__ == "__main__":
    target = Path("rehearsals/tour.html")
    publish(target, page("tour", studio()))
    print(target.resolve().as_uri())
