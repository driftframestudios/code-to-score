"""Build four complete arrangements with an editable answer on every bar."""

from fractions import Fraction
from itertools import accumulate
from pathlib import Path
from random import Random

import numpy as np

from .band import KIT_SEED, event, instruments
from .export import encode, page, pcm, publish
from .reference.instruments import bass, saw_bass, string
from .reference.lesson import RATE
from .reference.music import TAU, clock, hz, tone
from .tapes import CHORDS, SHELF, Section, Tape
from .window_seat import HARMONY


def reply(section: Section, bar: int) -> tuple[int, ...]:
    """A four-bar fill changes the last answer. The following bar starts afresh.

    >>> phrase = SHELF[1].form[1]
    >>> reply(phrase, 4), reply(phrase, 5)
    ((1, 2, 4, 5), (2, 5))
    """
    return section.fill if bar % 4 == 0 else section.motif


def pulse(tape: Tape):
    return Fraction(60 * RATE, tape.bpm * tape.pulse)


def edge(tape, start, count):
    """Round absolute eighths so the tempo survives a change of meter."""
    eighth = pulse(tape)
    origin = round(start * eighth)
    return [round((start + i) * eighth) - origin for i in range(count + 1)]


def voice(name, note):
    """One finite note. Each amplitude envelope reaches zero before its buffer ends."""
    if name == "finger":
        return string(note, False)
    if name == "round":
        return bass(note, 0.67)
    if name == "saw":
        return saw_bass(note, 0.32)
    if name == "plain":
        return tone(note, 0.66, 0.006, 4.6, 0.06)
    if name == "wash":
        return sum(tone(note, 1.48, 0.17, 0.94, 0.3, d) for d in (-0.003, 0.003))
    if name == "velvet":
        t = clock(1.04)
        phase = TAU * hz(note) * t
        bell = np.sin(phase + 1.25 * np.sin(phase * 2.001) * np.exp(-9 * t))
        return (
            bell
            * np.minimum(t / 0.01, 1)
            * np.exp(-3.7 * t)
            * np.minimum((t[-1] - t) / 0.1, 1)
        )
    if name == "bow":
        t = clock(1.12)
        phase = TAU * hz(note) * t + 0.18 * np.sin(TAU * 5 * t)
        return (np.sin(phase) + 0.16 * np.sin(2 * phase)) * np.sin(np.pi * t / t[-1]) ** 2
    # A finite set of partials keeps the brightest saw below Nyquist.
    t = clock(0.49)
    phase = TAU * hz(note) * t
    cutoff = {"dub": 1.6, "pulse": 4, "open": 9, "acid": 12}[name]
    sweep = 1.3 + cutoff * np.exp(-t * (16 if name == "acid" else 5))
    wave = np.zeros_like(t)
    for n in range(1, min(20, int(RATE / 2 / hz(note)))):
        resonance = 1 + (2.8 if name == "acid" else 0.2) * np.exp(-((n - sweep) ** 2))
        wave += resonance * np.sin(phase * n) / (n * (1 + (n / sweep) ** 4))
    return (
        wave
        * np.minimum(t / 0.006, 1)
        * np.exp(-5.1 * t)
        * np.minimum((t[-1] - t) / 0.07, 1)
    )


def sample(bank, name, note):
    key = f"{name}-{note}"
    if key not in bank:
        bank[key] = voice(name, note)
    return key


def hit(frame, key, gain, pan=0):
    return (frame, *event(0, key, gain, pan)[1:])


def glass_bar(song, i, section, local):
    """Keep Window Seat's written contours and its handoff between two bass voices."""
    source = song["bars"][i]
    bar = {**source, "bed": list(source["bed"])}
    rhythm = song["patterns"][i // 2]
    slots = section.fill if section.fill and local > section.bars // 2 else section.motif
    for j, step in enumerate(rhythm["guitar"]):
        key = bar["guitar"][j % len(bar["guitar"])]
        for delay, _, left, right in song["gains"]["guitar"]:
            bar["bed"].append((bar["edges"][step] + delay, key, left, right))
    return bar, slots, bar["plucks"], song["gains"]["pluck"]


def accompaniment(tape, section, local, index, edges, bank, rng):
    """Change the arrangement at section boundaries and the voicing every four bars."""
    groove = section.groove
    changes = tape.chords
    if groove == "home":
        changes = ("A♭maj9", "Fm9", "B♭m9", "E♭13sus4")
    chord = changes[index % len(changes)]
    root, tones = CHORDS[chord]
    bed, drums = [], []
    count = len(edges) - 1
    unit = 1 if tape.pulse == 3 else 2
    accents = tuple(i * unit for i in accumulate(section.groups[:-1], initial=0))
    turn = (local - 1) // 4

    def at(step):
        return round(step * edges[-1] / count)

    def place(step, sound, note, level, pan=0):
        bed.append(hit(at(step), sample(bank, sound, note), level, pan))

    def drum(step, key, level, pan=0):
        drums.append(hit(at(step), key, level, pan))

    def low(step, semitones=0):
        if section.bass != "Rest":
            place(step, section.bass.lower(), root + semitones, 0.21)

    if tape.palette == "Velvet":
        for j, note in enumerate(tones):
            place(0.037 * j, "velvet", note, 0.091, j * 0.22 - 0.4)
            if groove in ("roll", "return", "bow"):
                place(2.9, "wash", note, 0.048, 0.52 - j * 0.22)
        low(0)
        low(3, 7 if local % 2 else 0)
        if groove != "bow":
            drum(0, "kick", 0.19 if groove == "hush" else 0.29)
            drum(3, "rim" if groove in ("hush", "home") else "snare", 0.145)
            for i in range(6):
                drum(i, "brush", rng.uniform(0.027, 0.07), 0.44)
            if groove in ("sway", "roll", "return"):
                drum(4.5, "kick", 0.18)
                for i in (1.5, 2.5, 4.5, 5.5):
                    drum(i, "hat", 0.037, -0.22)
                if local % 4 == 0:
                    drum(5, "rim", 0.08)
                    drum(5.5, "rim", 0.1)
        lead = "bow" if groove == "bow" or (groove == "return" and turn % 2) else "velvet"
        echoes = [(0, 0.205, 0.26), (1.5, 0.062, -0.55)]
    elif tape.palette == "Acid":
        chord_voice = "dub" if groove in ("dub", "send", "close") else "pulse"
        for note in tones:
            place(0, chord_voice, note, 0.068, -0.29)
            if groove != "send":
                place(3, chord_voice, note, 0.046, 0.55)
                place(6, chord_voice, note, 0.027, -0.56)
        for i in (0, 3, 5, 7) if groove in ("sync", "break") else (0, 2, 4, 6):
            low(i, 12 if i == 7 else 0)
        if groove not in ("dub", "send"):
            kicks = (0, 2.5, 5.5) if groove in ("sync", "break") else (0, 2, 4, 6)
            for i in kicks:
                drum(i, "kick", 0.31)
            for i in (2, 6):
                drum(i, "snare", 0.209)
            for i in (1, 3, 5, 7):
                drum(i, "hat", rng.uniform(0.055, 0.085), 0.29)
            if groove == "break":
                for i in range(1, 7 if local % 4 == 0 else 3):
                    drum(6 + i / 3, "snare", 0.13 * 0.82**i, (-1) ** i * 0.53)
        lead = {"four": "pulse", "sync": "open", "break": "open", "acid": "acid"}.get(
            groove, "dub"
        )
        if groove == "close" and turn < 2:
            lead = "open" if turn == 0 else "pulse"
        echoes = [(0, 0.166, 0.22), (1.5, 0.072, -0.62), (3, 0.048, 0.62)]
    else:
        for j, note in enumerate(tones):
            if groove in ("wash", "tremolo", "lift"):
                place(0, "wash", note, 0.079, (-1) ** j * 0.63)
                place(accents[1], "wash", note, 0.059, (-1) ** j * -0.45)
        for i, slot in enumerate(accents):
            low(slot, 7 if i == 1 and local % 2 else 0)
            drum(slot, "kick" if i != 1 else "snare", 0.24 if groove != "clean" else 0.13)
        for i in range(count):
            place(i, "finger", tones[(i + turn) % len(tones)], 0.106, -0.46)
            drum(i, "brush", rng.uniform(0.028, 0.065), 0.6)
            if groove in ("tremolo", "lift"):
                place(i + 0.5, "finger", tones[-1] + 12, 0.066, 0.38)
                if i % 2:
                    drum(i, "hat", 0.06)
        lead = "bow" if groove == "wash" else "finger"
        echoes = [(0, 0.215, 0.29), (1.5, 0.068, -0.54), (3, 0.034, 0.61)]

    slots = reply(section, local)
    # Reverse alternate contours and rotate the opening tone every third phrase.
    melody = tones[::-1] if turn % 2 else tones
    keys = [sample(bank, lead, note + 12) for note in melody]
    if turn % 3 == 2:
        keys = keys[1:] + keys[:1]
    sends = [hit(at(delay), "", gain, pan) for delay, gain, pan in echoes]
    bar = {
        "name": chord,
        "edges": edges,
        "bed": bed,
        "drums": drums,
        "guitar": [],
        "plucks": [],
    }
    return bar, slots, keys, sends


def check_backing(tape, written):
    """Reject settings that would describe a different Window Seat backing."""
    bars = written["bars"]
    if (
        tape.seed != KIT_SEED
        or tape.pulse != 2
        or tape.chords != tuple(row[0] for row in HARMONY)
        or sum(section.bars for section in tape.form) != len(bars)
    ):
        raise ValueError("Match the seed, pulse, chord cycle and length to Window Seat.")
    index = 0
    for section in tape.form:
        if section.groove != "written" or section.groups != (2, 2) or section.bars < 1:
            raise ValueError("Use the written 4/4 rhythm section for Window Seat.")
        for _ in range(section.bars):
            bar = bars[index]
            if tuple(edge(tape, index * 8, 8)) != bar["edges"]:
                raise ValueError("Match the tempo to the Window Seat clock.")
            owners = {
                name.split("-")[0].title()
                for _, name, *_ in bar["bed"]
                if name.startswith(("bass-", "saw-"))
            }
            if (owners or {"Rest"}) != {section.bass}:
                raise ValueError(
                    f"Match the bass at bar {index + 1} to the Window Seat backing."
                )
            index += 1


def recording(tape, written, bank):
    if tape.palette == "Glass":
        check_backing(tape, written)
    rows, sections = [], []
    elapsed = steps = 0
    rng = Random(tape.seed)
    for section in tape.form:
        count = sum(section.groups) * (1 if tape.pulse == 3 else 2)
        sections.append(
            {
                "title": section.title,
                "cue": section.cue,
                "start": len(rows),
                "bass": section.bass,
                "groups": section.groups,
            }
        )
        for local in range(1, section.bars + 1):
            edges = edge(tape, steps, count)
            if tape.palette == "Glass":
                bar, slots, keys, sends = glass_bar(written, len(rows), section, local)
            else:
                bar, slots, keys, sends = accompaniment(
                    tape, section, local, len(rows), edges, bank, rng
                )
            # Every pad has a fixed pitch. Adding a pickup leaves later pitches intact.
            pitches = [keys[sum(n < i for n in slots) % len(keys)] for i in range(count)]
            plain = [sample(bank, "plain", int(key.split("-")[-1])) for key in pitches]
            rows.append(
                dict(
                    **bar,
                    slots=slots,
                    sounds=pitches,
                    plain=plain,
                    sends=sends,
                    section=len(sections) - 1,
                    frame=elapsed,
                )
            )
            steps += count
            elapsed += edges[-1]
    # This extra bar belongs only to an intentional ending. The loop skips it.
    root, chord = CHORDS[tape.chords[0]] if tape.palette != "Glass" else HARMONY[0][1:3]
    release = [hit(0, sample(bank, "round", root), 0.17)]
    for i, note in enumerate(chord):
        release.append(hit(0, sample(bank, "wash", note), 0.102, (-1) ** i * 0.41))
    rows.append(
        {
            "name": tape.chords[0],
            "edges": [0, 2 * RATE],
            "bed": release,
            "drums": [],
            "guitar": [],
            "plucks": [],
            "slots": [],
            "sounds": [],
            "plain": [],
            "sends": [],
            "section": len(sections) - 1,
            "frame": elapsed,
        }
    )
    return {
        "title": tape.title,
        "palette": tape.palette,
        "bpm": tape.bpm,
        "pulse": tape.pulse,
        "loop": tape.loop,
        "sections": sections,
        "bars": rows,
        "revision": tape.revision,
    }


def studio():
    written, bank = instruments()
    tapes = [recording(tape, written, bank) for tape in SHELF]
    return {
        "rate": RATE,
        "drive": written["drive"],
        "rules": written["rules"],
        "tapes": tapes,
        "bank": {
            name: encode(pcm(wave / np.max(np.abs(wave)))) for name, wave in bank.items()
        },
    }


def main():
    target = Path("rehearsals/soundscapes.html")
    try:
        publish(target, page("soundscapes", studio()))
    except OSError as exc:
        raise SystemExit(f"Check the rehearsal folder. {exc}") from exc
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
