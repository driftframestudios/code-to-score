"""Compile public musical choices for the Worker from the same score as the players."""

import json
from hashlib import sha256
from pathlib import Path

from . import directions, duet, ensemble, freeplay, listening, sketch, voicing
from .drop_context import SHAPES, WRITTEN, bars
from .entry import run_sync
from .export import publish
from .session_store import ORIGINAL


def replies(mask):
    """A set bit reserves that step for the musician.

    >>> replies(0b01001001)["Offbeats"]
    (1, 5, 7)
    """
    call = tuple(slot for slot in range(8) if mask & (1 << slot))
    return {name: freeplay.answer(call, name) for name in freeplay.CHOICES["reply"]}


async def comparisons():
    """Rank again after withdrawal. Send only the current source choices to each role."""
    passes = []
    for omit in (False, True):
        review = await listening.evaluate(without_pickup=omit)
        rendered = listening.audition(review)
        roles = []
        for take, row in zip(review.takes, rendered["takes"], strict=True):
            content = json.loads(take.packet.content)
            offered = ensemble.alternatives(content["examples"], content["plucks"])
            system, human = ensemble.prompt(content, offered)
            roles.append(
                {
                    "role": take.role,
                    "target": row["target"],
                    "sources": take.sources,
                    "instruction": system[1],
                    "evidence": json.loads(human[1]),
                }
            )
        passes.append(
            {
                "roles": roles,
                "original": rendered["original"],
                "clip": rendered["clips"][0],
            }
        )

    # Match the listening desk's exact stereo clips, including the previous bar's tails.
    bars = sorted({b for item in passes for role in item["roles"] for b in role["sources"]})
    choices = await listening.source_clips(ORIGINAL, bars)
    sources = {
        bar: {"slots": listening.heard(part), "clip": sha256(clip).hexdigest()}
        for bar, (part, clip) in choices.items()
    }
    return {"passes": passes, "sources": sources}


def catalog():
    return run_sync(acatalog)


async def acatalog():
    return {
        "compose": {
            "palettes": freeplay.PALETTES,
            "choices": freeplay.CHOICES,
            "song": {
                "choices": directions.CHOICES,
                "legacy": {
                    "choices": directions.CLASSIC,
                    "allowed": directions.CLASSIC_ALLOWED,
                },
                "profiles": directions.PROFILES,
                "grooveRules": directions.GROOVE_RULES,
                "figure": directions.FIGURE,
                "figureInstruction": directions.FIGURE_INSTRUCTION,
                "styles": directions.TAPE_STYLES,
                "studioInstruction": directions.STUDIO_INSTRUCTION,
                "drumTurns": directions.DRUM_TURNS,
                "allowed": directions.ALLOWED,
                "bounds": directions.BOUNDS,
                "tasks": directions.TASKS,
                "instruction": directions.INSTRUCTION,
            },
            "drop": {
                "allowed": directions.DROP_ALLOWED,
                "effects": directions.EFFECTS,
                "turn": directions.TURN_FIELDS,
                "roles": directions.TURN_ROLES,
                "fixedGuide": directions.FIXED_GUIDE,
                "arpPattern": directions.ARP_PATTERN,
                "arpGuide": directions.ARP_GUIDE,
                "guides": {
                    n: directions.turn_guide({"bars": n, "route": "Auto"})
                    for n in directions.TURN_ROLES
                },
                "bounds": directions.DROP_BOUNDS,
                "choices": directions.DROP_CHOICES,
                "instruction": directions.DROP_INSTRUCTION,
                "temperature": directions.DROP_TEMPERATURE,
                "written": WRITTEN,
                "bars": {
                    mode: {
                        name: bars(freeplay.TONICS[WRITTEN], mode, name)
                        for name in freeplay.MIX_HARMONIES
                    }
                    for mode in SHAPES
                },
            },
            "replies": [replies(mask) for mask in range(1, 255)],
        },
        "duet": {"keys": duet.KEYS, "pads": len(duet.DEGREES), "shapes": duet.SHAPES},
        "arrange": {
            "parts": sketch.PARTS,
            "chords": [name for name, *_ in sketch.HARMONY],
            "references": list(sketch.REFERENCES),
            "forms": {
                direction: {
                    section: sketch.DENSITY[recipe]
                    for section, recipe in zip(sketch.SECTIONS, recipes, strict=True)
                }
                for direction, recipes in sketch.BRIEFS.items()
            },
        },
        "voicing": {
            "scope": voicing.SCOPE,
            "first": voicing.START,
            "figure": voicing.FIGURE,
            "chords": {
                chord: {
                    "close": voicing.lead(chord),
                    "leap": voicing.lead(chord, leap=True),
                }
                for chord in voicing.TARGETS
            },
            "sources": {
                row["id"]: {"digest": row["digest"], "path": row["path"]}
                for row in voicing.sources()
            },
        },
        "compare": await comparisons(),
    }


def write_catalog():
    payload = json.dumps(catalog(), ensure_ascii=False, separators=(",", ":"))
    publish(
        Path(__file__).resolve().parents[1] / "cloudflare/catalog.json", payload.encode()
    )


if __name__ == "__main__":
    write_catalog()
