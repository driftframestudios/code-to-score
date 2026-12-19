"""Play an eight-bar exchange. The musician owns the call and both lead sounds."""

import json
from fractions import Fraction
from pathlib import Path

import numpy as np

from .afterglow_cues import ARPEGGIO
from .afterglow_voices import voice as afterglow
from .arpeggio import indices
from .band import event, kit
from .compose import distinct
from .export import page, pcm, publish, publish_bank
from .gallery import GALLERY, GESTURES, LEADS, SCALES, TONICS, lead, spellings, voicings
from .inference.replies import choice_schema, read_choices
from .reference.instruments import glass
from .reference.lesson import RATE, STEP_SAMPLES
from .soundscapes import voice

# Use the same portable settings in the home frame, a direct link and a saved loop.
OPENINGS = {
    "Low tide": {
        "brief": "Deep ambient trap. A soft falling reply over half-time drums.",
        "mix": (
            "palette=Velvet&call=036&camera=drift&display=echo&harmony=Undertow"
            "&direction=down&groove=Half-time&reply=Space&answerLead=Afterglow"
            "&answerFx=echo&mode=Aeolian&pulse=3-3-2&fill=Triplet"
        ),
    },
    "Night drive": {
        "brief": "Chill phonk with a steady kick and a syncopated bass.",
        "mix": (
            "palette=Hollow&call=0256&camera=breakbeat&display=arpeggio&harmony=Dusk"
            "&direction=bounce&groove=House&reply=Offbeats&bassline=Two-step"
            "&answerLead=Ember&tonic=E&mode=Dorian&fill=Rush"
        ),
    },
    "Glass steps": {
        "brief": "A jazzy two-step with a bouncing answer.",
        "mix": (
            "palette=Glass&call=036&camera=duet&display=auto&harmony=Turnaround"
            "&direction=bounce&groove=Two-step&reply=Offbeats"
        ),
    },
}

TOUR_FIGURE = "16-" + "".join(map(str, ARPEGGIO[:8]))
ARP_SHAPES = {
    "Tour": TOUR_FIGURE,
    "Lift": "8-0x13x213",
    "Cascade": "16-321x2101",
    "Sway": "8-02x130x2",
}
PALETTES = ("Glass", "Halo", "Velvet", "Acid", "Afterglow", "Plain")
# Bass and four close-position lead tones. The pad doubles the leads an octave down.
CHORDS = {
    "F♯maj7": (42, (66, 70, 73, 77)),
    "D♯m7": (39, (63, 66, 70, 73)),
    "Bmaj7": (35, (66, 70, 71, 75)),
    "C♯7": (37, (65, 68, 71, 73)),
    "G♯m7": (32, (66, 68, 71, 75)),
    "Emaj7": (40, (64, 68, 71, 75)),
}
PROGRESSIONS = {
    "Sunrise": ["F♯maj7", "C♯7", "D♯m7", "Bmaj7", "F♯maj7", "G♯m7", "Bmaj7", "C♯7"],
    "Undertow": ["D♯m7", "Bmaj7", "F♯maj7", "C♯7", "D♯m7", "Bmaj7", "Emaj7", "C♯7"],
    "Turnaround": ["G♯m7", "C♯7", "F♯maj7", "D♯m7", "G♯m7", "C♯7", "Bmaj7", "F♯maj7"],
}
# Keep the model's three familiar choices stable. Players can hold a two-chord
# vamp, borrow the flat seventh, or let a descending bass lead into the return.
MIX_HARMONIES = {
    **PROGRESSIONS,
    "Drift": ["F♯maj7", "D♯m7"] * 4,
    "Veil": ["F♯maj7", "F♯maj7", "Emaj7", "Bmaj7", "F♯maj7", "G♯m7", "Emaj7", "Emaj7"],
    "Dusk": ["D♯m7", "C♯7", "Bmaj7", "G♯m7", "D♯m7", "C♯7", "Bmaj7", "C♯7"],
    "Orbit": ["Bmaj7", "G♯m7", "C♯7", "F♯maj7", "Bmaj7", "D♯m7", "G♯m7", "C♯7"],
}
PATHS = {name: indices(4, name) for name in ("up", "down", "bounce")}
# Kick, backbeat and bass onsets in eighths.
GROOVES = {
    "House": ((0, 2, 4, 6), (2, 6), (1, 3, 5, 7)),
    "Two-step": ((0, 3, 5.5), (2, 6), (0, 2.5, 4, 7)),
    "Half-time": ((0, 3.5, 6), (4,), (0, 3.5, 6)),
}
CHOICES = {
    "harmony": tuple(PROGRESSIONS),
    "direction": tuple(PATHS),
    "groove": tuple(GROOVES),
    "reply": ("Space", "Offbeats", "Ripple"),
}


# The audio clock stays in 4/4. Each number counts eighths until the next accent.
PULSES = ("Plain", "3-3-2", "3-2-3", "2-3-3")
FILLS = {
    "Brush": (
        event(6.5, "rim", 0.12, -0.4),
        event(7, "brush", 0.22),
        event(7.5, "rim", 0.18, 0.4),
    ),
    "Rush": (
        event(6.5, "brush", 0.16),
        *(event(7 + i / 4, "snare", 0.08 + i * 0.04, (i - 1.5) / 4) for i in range(4)),
    ),
    "Triplet": tuple(
        event(6 + Fraction(2 * i, 3), "rim", 0.16 + 0.03 * i, 0.45 * (1 - i))
        for i in range(3)
    ),
    "Off": (),
}


def accents(pulse):
    """Place a rim on each group start while the eight-step call stays fixed.

    >>> [frame // STEP_SAMPLES for frame, *_ in accents("3-3-2")]
    [0, 3, 6]
    """
    if pulse == "Plain":
        return []
    if pulse not in PULSES:
        raise ValueError("Choose an eighth-note grouping.")
    first, second, _ = map(int, pulse.split("-"))
    return [event(slot, "rim", 0.15, -0.18) for slot in (0, first, first + second)]


def answer(call: tuple[int, ...], reply: str) -> tuple[int, ...]:
    """Give the answer a free eighth, even if the call takes every offbeat.

    >>> answer((0, 3, 6), "Offbeats")
    (1, 5, 7)
    >>> answer((1, 3, 5, 7), "Offbeats")
    (0,)
    """
    gaps = tuple(slot for slot in range(8) if slot not in call)
    if reply == "Ripple":
        return gaps
    if reply == "Offbeats":
        return tuple(slot for slot in gaps if slot % 2) or gaps[:1]
    if reply == "Space":
        return gaps[-1:]
    raise ValueError("Choose a reply rhythm.")


def read_request(raw):
    if not isinstance(raw, (bytes, str)) or len(raw) > 4096:
        raise ValueError("Send a short arrangement request.")
    request = json.loads(raw, object_pairs_hook=distinct)
    if type(request) is not dict or request.keys() != {"brief", "palette", "call"}:
        raise ValueError("Send your brief, palette and call.")
    brief, call = request["brief"], request["call"]
    if (
        request["palette"] not in PALETTES
        or type(brief) is not str
        or not 1 <= len(brief) <= 180
        or not brief.strip()
        or not brief.isprintable()
    ):
        raise ValueError("Choose a palette and write a brief of up to 180 characters.")
    if (
        type(call) is not list
        or not 1 <= len(call) <= 7
        or any(type(i) is not int or i not in range(8) for i in call)
        or call != sorted(set(call))
    ):
        raise ValueError("Send one to seven distinct eighths in order.")
    return request


async def propose(lane, raw):
    """Ask for four choices. The studio supplies every permitted onset and voice."""
    request = read_request(raw)
    schema = choice_schema(CHOICES)
    instruction = (
        "Arrange eight bars of music for this brief and fixed palette. "
        "The call lists zero-based eighth notes per bar. Choose a reply using its "
        "listed free slots. Match the harmony (Sunrise bright, Undertow minor, "
        "Turnaround jazzy), arpeggio direction and drum groove. Return JSON."
    )
    request["replies"] = {
        name: answer(tuple(request["call"]), name) for name in CHOICES["reply"]
    }
    response = await lane.run(
        [("system", instruction), ("human", json.dumps(request))], schema, seconds=15
    )
    result = read_choices(response.content, schema)
    return {"palette": request["palette"], **result}


def sample(wave):
    """Level-match the opening eighth, with headroom for sharp attacks."""
    rms = np.sqrt(np.mean(wave[:STEP_SAMPLES] ** 2))
    return pcm(wave * min(0.24 / rms, 0.97 / np.max(np.abs(wave))))


def bank() -> dict[str, bytes]:
    """Render one PCM clip per voice and pitch for the portable desk."""
    sounds = {name: sample(wave) for name, wave in kit().items()}
    for chord, (root, notes) in CHORDS.items():
        sounds["bass-" + chord] = sample(afterglow("bass", root, 0.37))
        sounds["pad-" + chord] = sample(
            sum(afterglow("pad", midi - 12, 2.25) for midi in notes)
        )
    for midi in sorted({note for _, notes in CHORDS.values() for note in notes}):
        for name in LEADS:
            match name:
                case "Silk" | "Hollow" | "Ember":
                    wave = lead(name, midi)
                case "Sweep":
                    wave = voice("acid", midi)
                case "Glass":
                    wave = glass(midi, False)
                case "Afterglow":
                    wave = afterglow("pluck", midi, 0.62)
                case _:
                    wave = voice("finger" if name == "Halo" else name.lower(), midi)
            sounds[f"{name}-{midi}"] = sample(wave)
    return sounds


def rhythm(kicks, backbeat, bass):
    return {
        "bass": [event(slot, "bass", 0.51) for slot in bass],
        "drums": [
            *(event(slot, "kick", 0.68) for slot in kicks),
            *(event(slot, "snare", 0.40, 0.08) for slot in backbeat),
            *(event(slot, "hat", 0.12 if slot % 2 else 0.064, -0.32) for slot in range(8)),
        ],
    }


def motif(notes, span):
    """Fit the attacks to eight steps and reserve room for an answer.

    >>> motif([(0, 66), (100, 69), (750, 73), (1750, 75)], 2000)
    [0, 3, 7]
    """
    return sorted({min(7, int(8 * at / span + 0.5)) for at, *_ in notes})[:7]


def pictures():
    """Use the first audible variation. Keep the film source untouched."""
    from .catalog import TAPES
    from .tape_parts import studies

    result = {}
    for key, study in studies("").items():
        take = next(item for item in study["choices"] if item["notes"])
        result[key] = {
            "title": TAPES[key].title,
            "steps": motif(take["notes"], study["span"]),
            "take": take["label"],
        }
    return result


def desk(banks, *, local=False):
    from . import directions
    from .afterglow_voices import HARMONICS
    from .home import ROOMS
    from .second_wind_score import SONGS, H
    from .second_wind_voices import SIGNALS, signal

    # An eight-bit key indexes all playable calls. Each has at least one note and one gap.
    modes = voicings(CHORDS)
    calls = [tuple(i for i in range(8) if mask & (1 << i)) for mask in range(1, 255)]
    return page(
        "freeplay",
        {
            "local": local,
            "openings": OPENINGS,
            "arpShapes": ARP_SHAPES,
            "turnTrials": directions.TURN_TRIALS,
            "drumTurns": directions.DRUM_TURNS,
            **banks,
            "directions": directions.CHOICES,
            "harmonics": HARMONICS,
            "figures": directions.FIGURE,
            "dropChoices": directions.DROP_CHOICES,
            "scales": {**SCALES, "Original": SCALES["Ionian"]},
            # Tiny synthesis recipes let Free Play share Arrangement's pickups
            # without fetching a backing tape while the loop is playing.
            "pickups": {
                "rate": RATE,
                "beat": 60 / SONGS["lead-sounds"].bpm,
                "signals": {
                    kind: signal(kind, SONGS["lead-sounds"].bpm, *H["Cm"])
                    for kind in SIGNALS
                },
            },
            "rate": RATE,
            "drive": 1.22,
            "bars": [
                {"edges": [i * STEP_SAMPLES for i in range(9)], "drums": [], "bed": []}
            ]
            * 8,
            "bank": {},
            "palettes": LEADS,
            "families": {lead: lead if lead in PALETTES else "Acid" for lead in LEADS},
            "tonics": TONICS,
            "spelling": {mode: [spellings(mode, key) for key in TONICS] for mode in modes},
            "modes": modes,
            "gestures": GESTURES,
            "gallery": GALLERY,
            "rooms": {k: v[0] for k, v in ROOMS.items() if k != "freeplay"},
            "choices": CHOICES,
            "pictures": pictures(),
            "chords": {name: notes for name, (_, notes) in CHORDS.items()},
            "progressions": MIX_HARMONIES,
            "paths": PATHS,
            "rhythms": {name: rhythm(*parts) for name, parts in GROOVES.items()},
            "accents": {pulse: accents(pulse) for pulse in PULSES},
            "fills": FILLS,
            "replies": {
                name: [answer(call, name) for call in calls] for name in CHOICES["reply"]
            },
        },
    )


VOICE_FILES = {
    name: f"freeplay-voices-{name.lower()}.js" for name in ("rhythm", "pad", *LEADS)
}


def voice_groups(samples: dict[str, bytes]) -> dict[str, dict[str, bytes]]:
    """Group pitches by instrument. A transposed lead can use any recorded pitch.

    >>> groups = voice_groups({"kick": b"a", "bass-G": b"b", "Glass-66": b"c"})
    >>> list(groups["rhythm"]), list(groups["Glass"])
    (['kick', 'bass-G'], ['Glass-66'])
    """
    groups: dict[str, dict[str, bytes]] = {}
    for key, raw in samples.items():
        name = key.partition("-")[0]
        family = name if name in VOICE_FILES else "rhythm"
        groups.setdefault(family, {})[key] = raw
    return groups


def publish_banks(directory: Path):
    """Share the same published files across standalone and connected players."""
    from .compact import bundle
    from .second_wind import publish as publish_tapes
    from .second_wind_score import SCORES

    shelf = {"low-orbit": 0, **{key: i for i, key in enumerate(SCORES, 1)}}
    voices = {}
    for family, samples in voice_groups(bank()).items():
        sounds = bundle((key, 1, value) for key, value in samples.items())
        voices[family] = {
            "url": publish_bank(directory / VOICE_FILES[family], sounds),
            "bytes": {key: len(raw) for key, raw in samples.items()},
        }
    return {
        "voiceBanks": voices,
        "tapes": sorted(
            publish_tapes(directory), key=lambda tape: shelf.get(tape["key"], len(shelf))
        ),
    }


def publish_desk(local=False):
    path = Path("rehearsals/freeplay.html")
    publish(path, desk(publish_banks(path.parent), local=local))
    return path


if __name__ == "__main__":
    print(publish_desk().resolve().as_uri())
