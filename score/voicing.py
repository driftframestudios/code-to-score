"""Hear the same arpeggio change chords, then try a different ending."""

import argparse
import json
from itertools import product
from pathlib import Path

from .afterglow_cues import ARPEGGIO
from .afterglow_voices import voice
from .arpeggio import CHORDS, indices
from .band import event
from .compose import distinct
from .export import encode, page, pcm, publish
from .gateway import Model
from .library import Library, Phrase
from .reference.lesson import RATE, STEP_SAMPLES

START = CHORDS[0]
TARGETS = {"D♯m7": CHORDS[1], "Bmaj7": (59, 63, 66, 70)}
FIGURE = ARPEGGIO[:8]
SCOPE = "studio/voicing-v1/bar-2/upper/120bpm/eighths"
PROJECT = "studio"


def lead(target: str, *, leap=False) -> tuple[int, ...]:
    """Keep shared notes in place, then minimize total travel in semitones.

    >>> lead("D♯m7")
    (66, 70, 73, 75)
    >>> lead("D♯m7", leap=True)
    (66, 70, 73, 87)
    """
    chord = TARGETS[target]
    # One representative of each pitch class, at most two octaves per voice.
    options = product(*((p, p + 12) for p in chord))

    def cost(notes):
        movement = tuple(abs(b - a) for a, b in zip(START, notes, strict=True))
        return sum(d != 0 for d in movement), sum(movement), notes

    close = min((tuple(sorted(pitches)) for pitches in options), key=cost)
    # In both progressions the top note changes. Keep the lower three voices.
    return (*close[:-1], close[-1] + 12) if leap else close


def sources():
    """Score each permitted pattern independently, before any choice of register."""
    shapes = (
        ("dance", "Dance", "ARPEGGIO[:8]", FIGURE),
        ("rise", "Rise", 'indices(4, "up") * 2', indices(4) * 2),
        ("turn", "Turn", 'indices(4, "bounce") + (0, 1)', indices(4, "bounce") + (0, 1)),
    )
    with Library() as library:
        library.rebuild(
            Phrase(
                name,
                "v1",
                "score/voicing.py",
                code,
                label,
                "Compare each chord position with the first bar.",
                "Afterglow pluck",
                1,
                tuple(range(8)),
                tuple(START[i] for i in path),
                "Apache-2.0" if name == "dance" else "MIT",
            )
            for name, label, code, path in shapes
        )
        rows = []
        for phrase in library.eligible(PROJECT):
            path = tuple(START.index(note) for note in phrase.notes)
            rows.append(
                {
                    "id": phrase.id,
                    "title": phrase.summary,
                    "code": phrase.operation,
                    "digest": phrase.digest,
                    "path": path,
                    "matches": sum(i == j for i, j in zip(path, FIGURE, strict=True)),
                }
            )
    return sorted(rows, key=lambda row: (-row["matches"], row["id"]))


def backing(root, bank):
    bass = f"bass-{root}"
    bank[bass] = voice("bass", root, 0.44)
    return [
        *(event(i, "kick", 0.26) for i in (0, 2, 4, 6)),
        *(event(i, "brush", 0.07, -0.25) for i in (1, 3, 5, 7)),
        *(event(i, "clap", 0.13, 0.22) for i in (2, 6)),
        *(event(i, bass, 0.22) for i in (0, 3, 5.5)),
    ]


def desk(local=False):
    bank = {
        "kick": voice("dance kick", 0),
        "brush": voice("dance open hat", 0, 0.2),
        "clap": voice("clap", 0),
    }
    chords = {}
    for title, root in TARGETS.items():
        chords[title] = {
            "root": root,
            "close": lead(title),
            "leap": lead(title, leap=True),
            "backing": backing(root[0] - 24, bank),
        }
    pitches = set(START)
    for chord in chords.values():
        for register in ("root", "close", "leap"):
            pitches.update(chord[register])
    # Let the last pluck release inside its own bar for exact A/B playback.
    for pitch in pitches:
        bank[str(pitch)] = voice("pluck", pitch, 0.24)
    return page(
        "voicing",
        {
            "local": local,
            "scope": SCOPE,
            "pin": Model().digest if local else "",
            "rate": RATE,
            "drive": 1.05,
            "bars": [{"edges": [i * STEP_SAMPLES for i in range(9)]}] * 2,
            "start": START,
            "figure": FIGURE,
            "chords": chords,
            "sources": sources(),
            "backing": backing(START[0] - 24, bank),
            "bank": {name: encode(pcm(wave)) for name, wave in bank.items()},
        },
    )


def read_choice(raw):
    """Resolve source versions on the server. Only reviewed shapes reach the model."""
    data = json.loads(raw, object_pairs_hook=distinct)
    if (
        type(data) is not dict
        or set(data) != {"scope", "revision", "chord", "register", "sources", "pin"}
        or data["scope"] != SCOPE
        or data["pin"] != Model().digest
        or type(data["revision"]) is not int
        or not 0 <= data["revision"] < 2**53
        or data["chord"] not in tuple(TARGETS)
        or data["register"] not in ("close", "leap")
        or type(data["sources"]) is not dict
        or not data["sources"]
    ):
        raise ValueError("Choose a current chord, register and source.")
    rows = {
        s["id"]: s["path"] for s in sources() if data["sources"].get(s["id"]) == s["digest"]
    }
    if rows.keys() != data["sources"].keys():
        raise ValueError("Refresh the approved sources.")
    return data, rows


async def reply(lane, raw):
    """Constrain the model to a source ID. The score owns the chord and time grid."""
    data, rows = read_choice(raw)
    schema = {
        "type": "object",
        "properties": {"source": {"type": "string", "enum": list(rows)}},
        "required": ["source"],
        "additionalProperties": False,
    }
    prompt = (
        "Choose a related arpeggio. Favor a rise to the highest position, then descend. "
        "Each row lists zero-based indices into the second chord, one per eighth. "
        "Answer in JSON with only the source ID in the source field."
    )
    context = {
        "first": START,
        "figure": FIGURE,
        "second": lead(data["chord"], leap=data["register"] == "leap"),
        "choices": rows,
    }
    answer = await lane.run(
        [("system", prompt), ("human", json.dumps(context))], schema, seconds=8
    )
    if type(answer.content) is not str or len(answer.content) > 128:
        raise ValueError("Return one source ID.")
    result = json.loads(answer.content, object_pairs_hook=distinct)
    if (
        type(result) is not dict
        or set(result) != {"source"}
        or result["source"] not in tuple(rows)
    ):
        raise ValueError("Choose an eligible source.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Enable the local model.")
    if parser.parse_args().local:
        try:
            from .studio_server import serve
        except ModuleNotFoundError:
            parser.error("Use the optional model command in score/voicing.md.")
        serve(desk, reply, "/voicing")
    else:
        path = Path("rehearsals/voicing.html")
        publish(path, desk())
        print(path.resolve().as_uri())


if __name__ == "__main__":
    main()
