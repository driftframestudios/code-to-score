"""Build the four-bar duet player or open it with the local model option."""

import argparse
import json
from pathlib import Path

import numpy as np

from .band import event, kit
from .compose import distinct
from .export import encode, page, pcm, publish
from .reference.instruments import bass, glass, string
from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import tone
from .window_seat import rhythm

KEYS = ("C", "D", "F", "G")
SHAPES = ("mirror", "rise", "fall", "repeat")
ROOTS = dict(zip(KEYS, (60, 62, 65, 67), strict=True))
DEGREES = (0, 2, 4, 7, 9)


def route_slots(slots, bars, *, delayed=False):
    """Keep attacks inside the chosen reply, including a rest before the first note.

    >>> route_slots((0, 3, 7, 9), 1, delayed=True)
    (1, 4)
    >>> route_slots((0, 3, 7, 9), 1, delayed=False)
    (0, 3, 7)
    """
    shift = int(delayed)
    return tuple(i + shift for i in slots if i + shift < 8 * bars)


def contours():
    """Index the answer by source pad and attack order."""
    return {
        "mirror": [[4 - pad] * 16 for pad in range(5)],
        "rise": [[(pad + n) % 5 for n in range(16)] for pad in range(5)],
        "fall": [[(pad - n) % 5 for n in range(16)] for pad in range(5)],
        "repeat": [[pad] * 16 for pad in range(5)],
    }


def phrase(bar):
    """Borrow the timing of two recorded Window Seat bars."""
    return [
        (i * 8 + step, (j + 2 * i) % len(DEGREES))
        for i in range(2)
        for j, step in enumerate(rhythm(bar + i).plucks)
    ]


def backing(root, bank):
    # I, vi, IV and V. The rim marks beats two and four.
    pattern = []
    for bar, (delta, upper) in enumerate(
        (
            (0, (4, 7, 11, 14)),
            (-3, (4, 7, 12, 14)),
            (-7, (4, 7, 9, 12)),
            (-5, (2, 5, 9, 12)),
        )
    ):
        pad = f"pad-{root}-{bar}"
        bank[pad] = sum(tone(root + n, 1.94, 0.11, 1.04, 0.21) for n in upper)
        hits = [event(0, pad, 0.105, 0.12)]
        for slot, distance in ((0, 0), (3, 7), (5.5, 0)):
            note = root - 24 + delta + distance
            voice = f"bass-{note}"
            if voice not in bank:
                bank[voice] = bass(note, 0.44)
            hits.append(event(slot, voice, 0.17))
        hats = [event(i, "brush" if i % 2 else "hat", 0.037, 0.32) for i in range(8)]
        hits.extend(hats)
        hits.extend(event(i, "kick", 0.26) for i in ((0, 3, 5) if bar % 2 else (0, 3.5, 4)))
        hits.extend(event(i, "rim", 0.12, -0.2) for i in (2, 6))
        pattern.append(hits)
    return pattern


def instruments():
    bank = kit()
    for root in ROOTS.values():
        for delta in DEGREES:
            pitch = root + delta
            bank[f"call-{pitch}"] = string(pitch, False)
            for shift in (-12, 0, 12):
                for interval in (0, 7):
                    note = pitch + shift + interval
                    # A short answer releases before the next step, even at the
                    # final allowed eighth. The original guitar keeps ringing.
                    key = f"reply-{note}"
                    if key not in bank:
                        wave = glass(note, False)[:STEP_SAMPLES].copy()
                        wave[-2400:] *= np.linspace(1, 0, 2400)
                        bank[key] = wave
    groove = {key: backing(root, bank) for key, root in ROOTS.items()}
    return groove, {
        key: encode(pcm(wave / np.max(np.abs(wave)))) for key, wave in bank.items()
    }


def desk(local=False):
    groove, bank = instruments()
    return page(
        "duet",
        {
            "rate": RATE,
            "drive": 1.0,
            "local": local,
            "keys": ROOTS,
            "degrees": DEGREES,
            "calls": {
                "Window Seat · bars 9–10": phrase(9),
                "Window Seat · bars 57–58": phrase(57),
                "Window Seat · bars 93–94": phrase(93),
                "Rest": [],
            },
            "bars": [{"edges": [i * STEP_SAMPLES for i in range(9)]}] * 4,
            "routes": {
                bars: {
                    mode: route_slots(range(16), bars, delayed=mode == "late")
                    for mode in ("echo", "late")
                }
                for bars in (1, 2)
            },
            "contours": contours(),
            "groove": groove,
            "bank": bank,
        },
    )


def read_call(raw):
    """Check the two-bar source and the part of the loop open for a reply."""
    data = json.loads(raw, object_pairs_hook=distinct)
    options = {
        "key": KEYS,
        "mode": ("trade", "duet"),
        "register": ("low", "middle", "high"),
        "density": ("same", "sparse"),
        "rhythm": ("echo", "late"),
    }
    if (
        type(data) is not dict
        or set(data) != options.keys() | {"start", "bars", "call", "intent"}
        or any(data[k] not in allowed for k, allowed in options.items())
    ):
        raise ValueError("Choose a key, placement and reply settings.")
    first = 3 if data["mode"] == "trade" else 1
    start, bars = data["start"], data["bars"]
    if (
        type(start) is not int
        or type(bars) is not int
        or bars not in (1, 2)
        or not first <= start <= first + 2 - bars
    ):
        raise ValueError("Keep the answer inside the chosen two bars.")
    intent, call = data["intent"], data["call"]
    if not isinstance(intent, str) or not intent.strip() or len(intent) > 180:
        raise ValueError("Give a short musical direction.")
    if not isinstance(call, list) or not 1 <= len(call) <= 16:
        raise ValueError("Play a call first.")
    last = -1
    for note in call:
        if (
            not isinstance(note, list)
            or len(note) != 2
            or any(type(v) is not int for v in note)
            or not last < note[0] < 16
            or not 0 <= note[1] < len(DEGREES)
        ):
            raise ValueError("Send one pad per eighth, in playing order.")
        last = note[0]
    return data


async def reply(lane, raw):
    """Ask for one contour. Timing, pitch bounds and permission to play stay in the editor."""
    call = read_call(raw)
    schema = {
        "type": "object",
        "properties": {"shape": {"type": "string", "enum": list(SHAPES)}},
        "required": ["shape"],
        "additionalProperties": False,
    }
    prompt = (
        "Choose one shape for the musician's reply. Call pairs are [eighth, pad]. "
        "repeat copies the pads. mirror flips 0 to 4, 1 to 3 and vice versa. "
        "rise and fall shift each successive note one more pad up or down, wrapping at the edges. "
        "Return JSON with just the shape."
    )
    answer = await lane.run(
        [("system", prompt), ("human", json.dumps(call))], schema, seconds=8
    )
    if not isinstance(answer.content, str) or len(answer.content) > 256:
        raise ValueError("Return one shape.")
    data = json.loads(answer.content, object_pairs_hook=distinct)
    if type(data) is not dict or set(data) != {"shape"} or data["shape"] not in SHAPES:
        raise ValueError("Choose a supported shape.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Enable the local model.")
    if parser.parse_args().local:
        try:
            from .studio_server import serve
        except ModuleNotFoundError:
            parser.error("Run the optional model command in score/duet.md.")
        serve(desk, reply, "/duet")
    else:
        path = Path("rehearsals/duet.html")
        publish(path, desk())
        print(path.resolve().as_uri())


if __name__ == "__main__":
    main()
