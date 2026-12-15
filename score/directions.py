"""Offer one bounded song direction. The browser builds the variations and plays them."""

import json

from . import freeplay
from .compose import distinct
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
    if type(song) is not dict or song.keys() != ALLOWED.keys() | BOUNDS.keys():
        raise ValueError("Send the intent, style, bars, bpm, meter and seed together.")
    for field, offered in ALLOWED.items():
        if song[field] not in offered:
            raise ValueError(f"Choose a listed {field}.")
    for field, (low, high) in BOUNDS.items():
        number = song[field]
        if type(number) is not int or not low <= number <= high:
            raise ValueError(f"Choose {field} from {low} to {high}.")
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
        schema = choice_schema(CHOICES)
        # Sending literal note signs keeps multilingual briefs inside the local wire budget.
        evidence = json.dumps({**request, "song": song}, ensure_ascii=False)
        prompt = [("system", system), ("human", evidence)]
        response = await lane.run(prompt, schema, seconds=15)
        return read_choices(response.content, schema)

    return propose
