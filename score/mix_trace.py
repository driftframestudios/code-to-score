"""Trace the written reply and kick pattern before effects or sample playback."""

from .freeplay import CHORDS, GROOVES, MIX_HARMONIES, PATHS, answer
from .gallery import TONICS, voicings

_SHAPES = voicings(CHORDS)


def trace(mix):
    """Continue the arpeggio across two bars. The bass pattern is independent.

    >>> from .mcp_mix import parse_mix
    >>> sparse = parse_mix("call=036&reply=Space&direction=up")
    >>> trace(sparse)["notes"]
    [(7, 66), (15, 68)]
    >>> trace(sparse | {"direction": "down"})["notes"]
    [(7, 75), (15, 71)]
    """
    slots = answer(tuple(map(int, mix["call"])), mix["reply"])
    path = PATHS[mix["direction"]]
    shift = TONICS.index(mix.get("tonic", "Fs")) - 6
    chords = MIX_HARMONIES[mix["harmony"]][:2]
    shapes = _SHAPES[mix.get("mode", "Original")]
    notes = []
    if mix["mute"][4] == "0":
        for bar, chord in enumerate(chords):
            tones = shapes[chord]["notes"]
            for step in slots:
                degree = path[len(notes) % len(path)]
                notes.append((8 * bar + step, tones[degree] + shift))
    kick, snare, _ = GROOVES[mix["groove"]]
    drums = mix["mute"][2] == "0"
    return {
        "notes": notes,
        "kick": list(kick) if drums else [],
        "snare": list(snare) if drums else [],
    }
