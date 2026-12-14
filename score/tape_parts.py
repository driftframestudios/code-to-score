"""Editable studies adapted from Driftframe Studios' Audible Patterns, Apache-2.0.

Each option pairs a decision with its attacks (milliseconds and MIDI note).
A zero note triggers the kit. The pinned masters keep the full arrangements.
See tapes.md and catalog.py for the source of each adaptation.
"""

from itertools import cycle, islice


def take(label, line, notes):
    return {"label": label, "line": line, "notes": sorted(notes)}


def phrase(label, line, pitches, step=250):
    return take(label, line, enumerate_notes(pitches, step))


def enumerate_notes(pitches, step):
    return [(index * step, note) for index, note in enumerate(pitches)]


def study(name, span, *choices, backing=()):
    return {"binding": name, "span": span, "choices": choices, "backing": backing}


def loops():
    melody = [78, 73, 70, 68, 66, 70, 73, 77]
    earlier = melody[:-1]
    guitar = [78, 70, 73, 68, 63, 66, 68, 61]
    piano = [n - 12 for n in guitar]
    first = (1, 4, 7)
    return {
        "lesson": study(
            "List · repeating eighths",
            2000,
            phrase("Eight notes", "take = take[:-1]  # player keeps the list", melody),
            phrase("Pop the last", "notes.pop()", islice(cycle(earlier), 8)),
            phrase("Restore E♯", "notes[:] = theme", melody),
        ),
        "duet": study(
            "Two rings · guitar and glass",
            2000,
            take(
                "Offbeat", "plucks = (1, 4, 7)", zip((250 * i for i in first), [78, 73, 70])
            ),
            take(
                "One eighth earlier",
                "plucks = tuple(i - 1 for i in plucks)",
                zip((250 * (i - 1) for i in first), [78, 73, 70]),
            ),
            backing=[(0, 73), (750, 70), (1500, 77)],
        ),
        "loops": study(
            "Twin reels · first downbeat to second",
            2000,
            phrase("Eight slots", "piano[:8]", piano),
            phrase("Rotate guitar", "wheel.rotate(1)", guitar[-1:] + guitar[:7]),
            phrase("Nine on piano", "piano.append(46)", [46] + piano[:7]),
        ),
    }


def queues():
    calls = {
        "A": ((0, 66), (1, 70), (2, 73), (4, 78)),
        "B": ((0, 78), (2, 73), (3, 70), (5, 66)),
        "C": ((0, 73), (1, 73), (3, 73), (4, 73), (6, 70)),
    }

    def queue(label, line, order):
        return take(
            label,
            line,
            [
                (2000 * i + 250 * j, n)
                for i, name in enumerate(order)
                for j, n in calls[name]
            ],
        )

    return {
        "answers": study(
            "Twin decks · play whole calls",
            6000,
            queue("A B C", "calls.popleft()", "ABC"),
            queue("C B A", "calls.pop()", "CBA"),
        ),
        "space": study(
            "Two slots · a third call arrives",
            6000,
            queue("Wait", "await queue.put('C')", "ABC"),
            queue("Drop C", "queue.put_nowait('C')  # raises QueueFull", "AB"),
            queue("Evict A", "deque('ABC', maxlen=2)", "BC"),
        ),
        "hits": study(
            "Receipt · reserve the snare",
            2000,
            take("Repeat", "play(hit)", [(500, 0), (1500, 0)]),
            take("Retry K7", "if key in score: return score[key][1]", [(500, 0)]),
            take("New ID K8", "key = 'K8'", [(500, 0), (1500, 0)]),
        ),
        "harmony": study(
            "Scale · admit a second voice",
            2000,
            take("Old score", "reply.base != lead.rev", []),
            take("Late reply", "bar >= reply.start", []),
            take(
                "Both checks pass",
                "play(reply.notes)",
                zip([0, 250, 750, 1000, 1500], [66, 69, 73, 74, 73]),
            ),
            backing=list(zip([0, 250, 750, 1000, 1500], [62, 66, 69, 71, 69])),
        ),
    }


def decisions():
    rotor = [74, 77, 81, 76]
    target = [(0, 65), (500, 69), (1000, 72), (1500, 67)]
    late = [*target[:2], (1250, 72), target[3]]
    other = [*target[:2], (1000, 74), target[3]]

    def compare(label, a, pitch_weight, timing_weight):
        def points(notes):
            return sum(
                pitch_weight * (note == goal) + timing_weight * (ms == at)
                for (ms, note), (at, goal) in zip(notes, target, strict=True)
            )

        expression = f"{pitch_weight} * pitch + {timing_weight} * timing"
        result = f"A {points(a)} · B {points(other)}"
        return take(
            label, expression + "\n" + result, a + [(t + 2000, n) for t, n in other]
        )

    tape = "GBEDBAGBDEGA"
    pitch = {"G": 67, "B": 71, "E": 76, "D": 74}
    query = "GBDE"

    def cut(hop):
        return [tape[i : i + 4] for i in range(0, 9, hop)]

    def aligned(clip):
        return sum(a == b for a, b in zip(clip, query))

    def listen(label, code, clip):
        return phrase(label, code, [pitch[n] for n in clip], 500)

    ranked = sorted(cut(2), key=lambda clip: len(set(clip) & set(query)), reverse=True)
    return {
        "ending": study(
            "Retrieval · last four notes",
            2000,
            listen("No overlap", "cut(4)[0]", cut(4)[0]),
            listen("Include offset 6", "cut(2)[3]", cut(2)[3]),
            listen(
                "First result", "max(ranked[:1], key=aligned)", max(ranked[:1], key=aligned)
            ),
            listen(
                "First two results",
                "max(ranked[:2], key=aligned)",
                max(ranked[:2], key=aligned),
            ),
        ),
        "echo": study(
            "Cache · answer after the call",
            4000,
            take("Same key", "cache[call]", [(2000, 70), (2500, 68), (3000, 66)]),
            take("Include home", "cache[call, home]", [(2000, 70), (2500, 68), (3000, 61)]),
            backing=[(0, 70), (500, 68)],
        ),
        "beat": study(
            "Turntable · one note per turn",
            4000,
            phrase(
                "Drain keys first", "yield from keys", [62, 59, 57, 55, 57, 62, 76, 74], 500
            ),
            phrase("Take turns", "ready.rotate(-1)", [62, 76, 59, 74, 57, 55, 57, 62], 500),
            phrase("Add bell", "ready.append(bell)", [62, 76, 83, 57, 74, 81, 59, 62], 500),
        ),
        "circles": study(
            "Rotor · stop on a repeat",
            2000,
            phrase("Back at D", "notes[4:] + notes[:4]", rotor, 500),
            phrase("Start at A", "notes[2:] + notes[:2]", rotor[2:] + rotor[:2], 500),
            phrase("Start at E", "notes[3:] + notes[:3]", rotor[3:] + rotor[:3], 500),
        ),
        "takes": study(
            "A then B · match F A C G on even eighths",
            4000,
            compare("Favor pitch", late, 2, 1),
            compare("Favor timing", late, 1, 2),
            compare("Equal weight", late, 1, 1),
            compare("Move C earlier", target, 1, 2),
        ),
    }


def timing(mix):
    velvet = "velvet" in mix
    pitches = [67, 74, 69, 71] if "nylon" in mix else [64, 71, 74, 66]

    def late(times):
        return [(625 * i + delay, pitches[i]) for i, delay in enumerate(times)]

    def chain(at, before, roll=False):
        label = "Snap → delay" if before else "Delay → snap"
        line = "snap(t) + 100" if before else "snap(t + 100)"

        def snap(t):
            return (t + 125) // 250 * 250

        attack = snap(at) + 100 if before else snap(at + 100)
        if roll:
            return take(label, line, [(attack + 100 * i, 0) for i in range(4)])
        notes = (
            [(0, 63), (attack, 72), (1000, 67), (1250, 65)]
            if velvet
            else [(0, 66), (attack, 76), (1000, 69), (1500, 71), (1750, 69)]
        )
        return take(f"{at} · {label}", line, notes)

    beats = [i * 625 for i in range(8)]
    return {
        "delays": study(
            "Latency · 60 ms mean",
            2500,
            take("Even", "[60] * 4", late([60] * 4)),
            take("Late third", "[0, 0, 240, 0]", late([0, 0, 240, 0])),
            take("Late second", "[0, 240, 0, 0]", late([0, 240, 0, 0])),
        ),
        "order": study(
            "Effects · 250 ms grid",
            1500 if velvet else 2000,
            *(chain(t, first) for t in (460, 560) for first in (True, False)),
        ),
        "breakbeat": study(
            "Feedback · four snare hits",
            2000,
            chain(460, True, True),
            chain(460, False, True),
        ),
        "drift": study(
            "Clock · eight dotted quarters",
            5000,
            phrase("Wait after work", "sleep(period)", [0] * 8, 650),
            phrase("Absolute time", "start + i * period", [0] * 8, 625),
            take(
                "Recover",
                "max(now, deadline)",
                [(max(t, 2050) if i == 3 else t, 0) for i, t in enumerate(beats)],
            ),
        ),
        "ties": study(
            "Heap · switch and snare",
            4000,
            take("Name breaks ties", "(time, name)", [(1000, 0), (3000, 0), (3187.5, 0)]),
            take(
                "Arrival breaks ties",
                "(time, sequence, event)",
                [(1000, 0), (1187.5, 0), (3000, 0), (3187.5, 0)],
            ),
            take(
                "Reverse arrivals",
                "(time, sequence, event)",
                [(1000, 0), (3000, 0), (3187.5, 0)],
            ),
        ),
    }


def edits():
    def chord(third, offset):
        return [
            (offset, 60),
            (offset + 500, third),
            (offset + 1000, 67),
            (offset + 1500, 55),
            (offset + 1750, 59),
            (offset + 2000, 62),
        ]

    left = {2: 69, 5: 72}
    right = {4: 76, 7: 74, 5: 79}

    def beats(voice):
        return [((beat - 1) * 500, n) for beat, n in voice.items()]

    bass = [(0, 29), (750, 41), (1250, 36)]
    lead = [(250, 75), (1000, 80)]
    return {
        "chords": study(
            "Copy · two five-beat bars",
            5000,
            take("Shared chord", "take = base.copy()", chord(63, 0) + chord(63, 2500)),
            take(
                "Copy chord one", "take[0] = base[0].copy()", chord(64, 0) + chord(63, 2500)
            ),
        ),
        "changes": study(
            "Merge · beat five",
            3500,
            take("Right wins", "left | right", beats(left | right)),
            take("Left wins", "right | left", beats(right | left)),
            take("Keep both", "(left[5], right[5])", beats(left) + beats(right)),
        ),
        "revisions": study(
            "Revisions · first six eighths",
            1500,
            take("Old take", "score = stale", bass[:1] + lead + [(500, 77)]),
            take("Reject", "base != current", bass + lead),
            take("Reapply", "replace(current, lead=lead)", bass + lead + [(500, 77)]),
        ),
        "chorus": study(
            "Mixer · chorus melody",
            1250,
            take("Shared gain", "solo = chorus.copy()", []),
            take(
                "Split cable",
                "solo['lead'] = solo['lead'].copy()",
                zip([0, 1250 / 3, 625, 6250 / 6], [76, 83, 85, 83]),
            ),
        ),
    }


def default_pairs(notes, accents):
    """Read one accent per pitch, keeping the last D when the accents end.

    >>> list(default_pairs("CD", [2]))
    [('C', 2), ('D', 1)]
    >>> list(default_pairs("CD", [2, 1, 2]))
    [('C', 2), ('D', 1)]
    """
    levels = iter(accents)
    for note in notes:
        yield note, next(levels, 1)


def iteration():
    def verse(line):
        yield from line

    line = [69, 72, 74, 77, 76, 74, 72, 69]
    slots = [i * 117.1875 for i in (0, 3, 6, 10, 16, 19, 22, 26)]
    reader = verse(line)
    list(reader)
    notes = [65, 69, 72, 76, 74]
    accents = [2, 1, 1, 2]

    def paired(pairs):
        return [(1000 * i, n, gain) for i, (n, gain) in enumerate(pairs)]

    def streaming():
        delivered = []
        try:
            for note, accent in zip(notes, accents, strict=True):
                delivered.append((note, accent))
        except ValueError:
            # The film lets the prefix sound before reporting the mismatch.
            return paired(delivered)
        return paired(delivered)

    prefix = paired(zip(notes, accents))
    return {
        "verses": study(
            "Iterator · second reader",
            3750,
            take("Exhausted", "iter(spent_reader)", zip(slots, iter(reader))),
            take("Read again", "verse(line)", zip(slots, verse(line))),
            take("Saved A", "tuple(verse(line))", zip(slots, tuple(verse(line)))),
        ),
        "pairing": study(
            "Pairing · pitches and accents",
            5000,
            take("Shortest", "zip(notes, accents)", prefix),
            take(
                "Strict prefix, then error", "zip(notes, accents, strict=True)", streaming()
            ),
            take(
                "Check first",
                "len(notes) == len(accents)",
                prefix if len(notes) == len(accents) else [],
            ),
            take(
                "Default for D",
                "[(note, next(levels, 1)) for note in notes]",
                paired(default_pairs(notes, accents)),
            ),
        ),
    }


def studies(mix):
    return loops() | queues() | decisions() | timing(mix) | edits() | iteration()
