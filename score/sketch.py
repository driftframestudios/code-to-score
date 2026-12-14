"""Compile a short score and its instruments for the editable arrangement desk."""

import argparse
import json
from pathlib import Path

import numpy as np

from .band import event, kit, strum
from .export import encode, page, pcm, publish
from .library import examples
from .reference.instruments import bass, glass
from .reference.lesson import RATE, STEP_SAMPLES
from .window_seat import HARMONY

PARTS = ("Drums", "Bass", "Guitar", "Answer")
SECTIONS = ("A", "B", "C", "D")
# Each pair of strings describes the first and second bar in one section.
# Indices begin on the downbeat and count eighths.
FORM = {
    "groove": ("012456 0124567", "034 035", "03 04", "147 14"),
    "lift": ("01234567 0123567", "0357 0347", "036 136", "1257 0256"),
    "space": ("026 02", "04 0", "0 3", "14 3"),
    "drift": ("1 7", "0 5", "03 06", "2 17"),
}
BRIEFS = {
    "Warm groove, sparse second half": ("groove", "lift", "space", "drift"),
    "Two-step lift": ("space", "groove", "lift", "lift"),
    "Quiet ending": ("lift", "groove", "space", "space"),
}
# Keep the chosen density in both local and offline arrangements.
DENSITY = {
    "groove": ("groove", "lift"),
    "lift": ("lift", "groove"),
    "space": ("space", "drift"),
    "drift": ("drift", "space"),
}
REFERENCES = {
    p.id: p.slots for p in examples() if p.id in ("window-89", "window-93", "window-57")
}


def answer(chord, slots):
    """Use attack order for pitch and the borrowed slots for timing.

    >>> answer(0, (1, 4))
    [(1, 73), (4, 78)]
    >>> answer(1, (1, 4))
    [(1, 70), (4, 75)]
    """
    pitches = HARMONY[chord][3]
    return [(slot, pitches[i % len(pitches)]) for i, slot in enumerate(slots)]


def instruments():
    waves = kit()
    palette = []
    for i, (_, root, chord, _) in enumerate(HARMONY):
        waves[f"strum-{i}"] = strum(chord)
        row = []
        for slot, pitch in answer(i, range(8)):
            key = root + (0, 0, 12, 7, 0, 0, 7, 12)[slot]
            waves[f"bass-{key}"] = bass(key, 0.23)
            waves[f"glass-{pitch}"] = glass(pitch, False)
            drum = ("kick", "hat", "snare", "brush", "kick", "kick", "snare", "hat")[slot]
            # Glass is indexed by attack order. The other voices follow the beat.
            row.append(
                [
                    event(0, drum, {"kick": 0.43, "snare": 0.23}.get(drum, 0.12)),
                    event(0, f"bass-{key}", 0.24),
                    event(0, f"strum-{i}", 0.20, -0.35),
                    event(0, f"glass-{pitch}", 0.22, 0.26),
                ]
            )
        palette.append(row)
    bank = {key: encode(pcm(wave / np.max(np.abs(wave)))) for key, wave in waves.items()}
    return palette, bank


def desk(local=False):
    palette, bank = instruments()
    bar = {"edges": [STEP_SAMPLES * i for i in range(9)], "bed": [], "drums": []}
    return page(
        "sketch",
        {
            "rate": RATE,
            "drive": 1.2,
            "bars": [bar] * 8,
            "parts": PARTS,
            "sections": SECTIONS,
            "chords": [row[0] for row in HARMONY],
            "references": REFERENCES,
            "recipes": {
                name: [[list(map(int, slots)) for slots in pair.split()] for pair in rows]
                for name, rows in FORM.items()
            },
            "briefs": BRIEFS,
            "density": DENSITY,
            "palette": palette,
            "bank": bank,
            "local": local,
        },
    )


def _distinct(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Use each field once.")
    return dict(pairs)


def read_request(raw):
    data = json.loads(raw, object_pairs_hook=_distinct)
    if type(data) is not dict or set(data) != {
        "direction",
        "intent",
        "start",
        "end",
        "parts",
        "chords",
        "reference",
        "locks",
    }:
        raise ValueError("Check the brief.")
    if type(data["direction"]) is not str or data["direction"] not in BRIEFS:
        raise ValueError("Choose a direction.")
    start, end = data["start"], data["end"]
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= 8:
        raise ValueError("Select bars 1 through 8.")
    if not isinstance(data["intent"], str) or not 1 <= len(data["intent"].strip()) <= 180:
        raise ValueError("Use a short musical direction.")
    for key in ("parts", "locks"):
        names = data[key]
        if (
            type(names) is not list
            or any(name not in PARTS for name in names)
            or len(set(names)) != len(names)
        ):
            raise ValueError("Choose each track once.")
    if not data["parts"] or set(data["parts"]).intersection(data["locks"]):
        raise ValueError("Choose an unlocked track.")
    if (
        type(data["chords"]) is not list
        or len(data["chords"]) != 8
        or any(c not in [x[0] for x in HARMONY] for c in data["chords"])
    ):
        raise ValueError("Choose a chord for each bar.")
    if data["reference"] not in ("", *REFERENCES) or (
        data["reference"] and "Answer" not in data["parts"]
    ):
        raise ValueError("Choose a rhythm for the answer.")
    return data


async def arrange(lane, raw):
    """Let the model pick a form. The editor owns the allowed notes and region."""
    data = read_request(raw)
    instructions = (
        "Plan four two-bar sections A to D at 120 bpm, 4/4. A is bars 1-2. "
        "Select groove (warm), lift (driving), space (sparse) or drift (softest) "
        "for each. The editor applies only requested bars and parts. A reference "
        "fixes the answer rhythm. Return only the four choices as JSON."
    )
    allowed = {
        s: DENSITY[recipe]
        for s, recipe in zip(SECTIONS, BRIEFS[data["direction"]], strict=True)
    }
    schema = {
        "type": "object",
        "properties": {s: {"type": "string", "enum": list(allowed[s])} for s in SECTIONS},
        "required": list(SECTIONS),
        "additionalProperties": False,
    }
    result = await lane.run(
        [("system", instructions), ("human", json.dumps(data, ensure_ascii=False))], schema
    )
    form = json.loads(result.content, object_pairs_hook=_distinct)
    if (
        type(form) is not dict
        or set(form) != set(SECTIONS)
        or any(type(v) is not str or v not in allowed[k] for k, v in form.items())
    ):
        raise ValueError("Choose one recipe per section.")
    return [form[key] for key in SECTIONS]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local", action="store_true", help="Serve the editor with the local model option."
    )
    args = parser.parse_args()
    if args.local:
        try:
            from .studio_server import serve
        except ModuleNotFoundError:
            parser.error(
                "Install the optional composer tools with the command in score/sketch.md."
            )
        serve(desk, arrange, "/arrange")
    else:
        path = Path("rehearsals/sketch.html")
        publish(path, desk())
        print(path)


if __name__ == "__main__":
    main()
