"""Offer one bounded song direction. The browser builds the variations and plays them."""

import json

from . import freeplay
from .compose import distinct
from .drop_context import SHAPES, bars
from .inference.replies import choice_schema, read_choices

# These effects add hits to the drum stem. Manual pads can still shape other
# stems with drums off, but a generated snare roll should include the snare.
DRUM_TURNS = ("Roll", "Swell", "Half-time", "Fake-out")

# Frozen choices from the synthetic transition study. The player renders both
# from the same bar, including the listener's current instruments and mutes.
TURN_TRIALS = (
    {
        "brief": "Let the drums fade first and leave the chords hanging. Into Chillhop.",
        "first": "Fake-out",
        "second": "Air",
    },
    {
        "brief": "Slow the backbeat without changing tempo. Into Trap.",
        "first": "Swell",
        "second": "Half-time",
    },
    {
        "brief": "Surprise me at the change. Into Neo-soul.",
        "first": "Swell",
        "second": "Half-time",
    },
)

CHOICES = {
    "groove": (
        "Bossa",
        "Trap",
        "Chillhop",
        "Shoegaze",
        "Two-step",
        "Neo-soul",
        "Synthwave",
        "Post-rock",
        "Dub",
        "Breakbeat",
        "House",
    ),
    "lead": ("Silk", "Hollow", "Ember", "Glass", "Velvet", "Halo"),
    "contour": ("rise", "fall", "bounce"),
    "transition": ("Roll", "Air", "Echo", "Fake-out", "Swell", "Half-time", "Rewind"),
    "accent": ("harbor", "wood", "glass", "none"),
    "color": ("major", "minor", "suspended"),
}
TASKS = {
    "directions": "Pick a new direction for this section, including the way into it.",
    "transition": "Design the change into the next groove. Pick a transition and accent that set it up.",
}
ALLOWED = {
    "intent": tuple(TASKS),
    "style": ("Original", *CHOICES["groove"]),
    "meter": ("4/4", "6/8"),
}
BOUNDS = {"bars": (1, 16), "bpm": (50, 200), "seed": (0, 65535)}
INSTRUCTION = (
    "The brief describes music. The call gives zero-based positions in an eight-step "
    "pattern. The song describes the starting section. Use its seed as a variation cue. "
    "Choose one allowed value for each of six fields. Return only JSON."
)


# Only Free Play asks for notes. A saved Arrangement still uses the original
# six fields. Sample a fresh figure within the same one-call, 96-token budget.
DROP_TEMPERATURE = 0.75
DROP_CHOICES = {
    "transition": CHOICES["transition"],
    "lead": CHOICES["lead"],
    "articulation": ("Slide", "Staccato", "Arpeggio"),
    "rhythm": ("Syncopated", "Rush", "Space", "Triplet"),
    **dict.fromkeys("abcd", tuple("12345678")),
    "accent": CHOICES["accent"],
}
DROP_ALLOWED = {
    "intent": ("drop",),
    "style": tuple(freeplay.GROOVES),
    "meter": ("4/4",),
    "tonic": freeplay.TONICS,
    "mode": tuple(SHAPES),
    "harmony": tuple(freeplay.MIX_HARMONIES),
    "direction": freeplay.CHOICES["direction"],
    "reply": freeplay.CHOICES["reply"],
    "drums": (True, False),
}
DROP_BOUNDS = {"bars": (8, 8), "bpm": (120, 120), "seed": BOUNDS["seed"]}
DROP_INSTRUCTION = (
    "Write a four-note motif for a drop over the loop. Use the brief as music, seed for variety. "
    "Call and replySteps are eighths from 0. Each bar lists bass then four MIDI notes. "
    "Write a,b,c,d in order, 1 low to 8 high. Vary intervals around the call. "
    "Choose rhythm, articulation, lead, transition and arrival accent. Return only JSON."
)


def drop_choices(drums: bool) -> dict:
    """Offer effects the musician can hear before spending a model call.

    >>> drop_choices(False)["transition"]
    ('Air', 'Echo', 'Rewind')
    >>> "Roll" in drop_choices(True)["transition"]
    True
    """
    if drums:
        return DROP_CHOICES
    active = tuple(t for t in CHOICES["transition"] if t not in DRUM_TURNS)
    return {**DROP_CHOICES, "transition": active}


def instruction(song: dict) -> str:
    """Admit the section before asking a model for a transition.

    >>> section = dict(intent="transition", style="Dub", bars=16, bpm=92, meter="6/8", seed=1)
    >>> instruction(section).startswith("Design the change")
    True
    >>> instruction({**section, "bars": 17})
    Traceback (most recent call last):
    ...
    ValueError: Choose bars from 1 to 16.
    """
    if type(song) is not dict:
        raise ValueError("Send a song section.")
    drop = song.get("intent") == "drop"
    allowed, bounds = (DROP_ALLOWED, DROP_BOUNDS) if drop else (ALLOWED, BOUNDS)
    if song.keys() != allowed.keys() | bounds.keys():
        raise ValueError("Send the complete settings for this request.")
    for field, offered in allowed.items():
        if type(song[field]) is not type(offered[0]) or song[field] not in offered:
            raise ValueError(f"Choose a listed {field}.")
    for field, (low, high) in bounds.items():
        number = song[field]
        if type(number) is not int or not low <= number <= high:
            raise ValueError(f"Choose {field} from {low} to {high}.")
    if drop:
        return DROP_INSTRUCTION
    return TASKS[song["intent"]] + " " + INSTRUCTION


def composer(ordinary):
    """Route the optional song context on the existing Free Play inference lane."""

    async def propose(lane, raw):
        if not isinstance(raw, (bytes, str)) or len(raw) > 4096:
            raise ValueError("Send a short arrangement request.")
        data = json.loads(raw, object_pairs_hook=distinct)
        if type(data) is not dict or "song" not in data:
            return await ordinary(lane, raw)
        song = data.pop("song")
        request = freeplay.read_request(json.dumps(data))
        system = instruction(song)
        choices, temperature = CHOICES, 0
        if song["intent"] == "drop":
            choices, temperature = drop_choices(song["drums"]), DROP_TEMPERATURE
            request["replySteps"] = freeplay.answer(tuple(request["call"]), song["reply"])
            request["bars"] = bars(song["tonic"], song["mode"], song["harmony"])
        schema = choice_schema(choices)
        # Keep even a multilingual brief inside the local wire budget.
        evidence = json.dumps(
            {**request, "song": song}, ensure_ascii=False, separators=(",", ":")
        )
        prompt = [("system", system), ("human", evidence)]
        response = await lane.run(prompt, schema, seconds=15, temperature=temperature)
        return read_choices(response.content, schema)

    return propose
