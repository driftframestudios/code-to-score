"""Trace the written reply and kick pattern before effects or sample playback."""

from .drop_context import SHAPES, bars
from .freeplay import GROOVES, MIX_HARMONIES, PATHS, answer
from .gallery import spellings


def drop_chords(mix, bar: int, approach: int | None = None):
    """Read the chord under a drop and the chord on the next downbeat.

    A loop returns to bar one. In C Dorian the first chord contains both
    58 and 60. A pickup at 59 lands on the lower of those two neighbors.

    >>> mix = {"tonic": "C", "mode": "Dorian", "harmony": "Veil"}
    >>> turn = drop_chords(mix, 8, 59)
    >>> turn["current"]["name"], turn["following"]["bar"], turn["following"]["name"]
    ('B♭maj7', 1, 'Cm7')
    >>> turn["landing"]
    {'approach': 59, 'pitch': 58, 'semitones': -1}
    """
    tonic, mode = mix.get("tonic", "Fs"), mix.get("mode", "Original")
    harmony = mix["harmony"]
    chords = bars(tonic, mode, harmony)
    names = spellings(mode, tonic)

    def chord(index):
        root, *notes = chords[index]
        symbol = MIX_HARMONIES[harmony][index]
        name = names[root % 12] + SHAPES[mode][symbol]["quality"]
        return {"bar": index + 1, "name": name, "root": root, "notes": notes}

    following = chord(bar % len(chords))
    result = {"current": chord(bar - 1), "following": following}
    if approach is not None:
        # Match songHarmony.nearest across octaves and keep both MIDI edges playable.
        targets = {n % 12 for n in (following["root"], *following["notes"])}
        pitch = min(
            (n for n in range(128) if n % 12 in targets),
            key=lambda n: (abs(n - approach), n),
        )
        result["landing"] = {
            "approach": approach,
            "pitch": pitch,
            "semitones": pitch - approach,
        }
    return result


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
    chords = bars(mix.get("tonic", "Fs"), mix.get("mode", "Original"), mix["harmony"])
    notes = []
    if mix["mute"][4] == "0":
        for bar, (_, *tones) in enumerate(chords[:2]):
            for step in slots:
                degree = path[len(notes) % len(path)]
                notes.append((8 * bar + step, tones[degree]))
    kick, snare, _ = GROOVES[mix["groove"]]
    drums = mix["mute"][2] == "0"
    return {
        "notes": notes,
        "kick": list(kick) if drums else [],
        "snare": list(snare) if drums else [],
    }
