"""Offer one bounded song direction. The browser builds the variations and plays them."""

import json
import re

from . import freeplay
from .compose import distinct
from .drop_context import SHAPES, bars
from .inference.replies import choice_schema, read_choices
from .second_wind_score import SCORES, SONGS

# These effects add hits to the drum stem. Manual pads can still shape other
# stems with drums off, but a generated snare roll should include the snare.
DRUM_TURNS = ("Roll", "Swell", "Half-time", "Fake-out")
EFFECTS = {
    "Roll": "An accelerating snare roll builds to the next beat.",
    "Air": "The rhythm fades early, leaving the pitched parts exposed.",
    "Echo": "The sound recedes into delayed repeats.",
    "Fake-out": "A sudden gap, one false entrance and a second gap.",
    "Swell": "A rising wash of brushes with a dip in the middle.",
    "Half-time": "A slow backbeat replaces the drums.",
    "Rewind": "The second half pulls the recorded sound backwards.",
}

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

CLASSIC = {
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
    "transition": tuple(EFFECTS),
    "accent": ("harbor", "wood", "glass", "none"),
    "color": ("major", "minor", "suspended"),
}
# The tape ID selects the expanded catalog. A cached player still receives
# only choices it can play. Never infer capabilities from a musician's text.
PROFILES = {
    "Velvet trails": "long plucked echoes",
    "Double tide": "two waves of rolling hats",
    "Undertow": "low slides with the drums falling away",
    "Glass cascade": "cascading triplets",
    "Pressure wave": "staccato notes and a rising snare roll",
    "Afterimage": "a reverse chord swell",
}
TAPE_STYLES = {key: tape.style for key, tape in {**SONGS, **SCORES}.items()} | {
    "loop": "Free Play"
}
GROOVES = (
    "Ambient trap",
    "Witch house",
    "Drag",
    "Cloud rap",
    "Phonk",
    "Drift phonk",
    "Chill phonk",
    "Dark R&B",
    "Alt-R&B",
    "Trap soul",
)
FILM_LEADS = ("Chime", "Electric", "Finger", "Bell", "Pluck", "Gaze")
CHOICES = {
    **CLASSIC,
    "groove": (*CLASSIC["groove"], *GROOVES),
    "lead": tuple(dict.fromkeys((*CLASSIC["lead"], *freeplay.LEADS, *FILM_LEADS))),
    "transition": (*CLASSIC["transition"], *PROFILES),
}

# Both runtimes use this small vocabulary. Match a complete style name before
# considering shorter names inside it, such as House inside Witch house.
GROOVE_NAMES = {
    **{name.lower().replace("-", " "): name for name in CHOICES["groove"]},
    "deep ambient trap": "Ambient trap",
    "pbr&b": "Alt-R&B",
    "pbrnb": "Alt-R&B",
    "alternative r&b": "Alt-R&B",
    "dark rnb": "Dark R&B",
    "alt rnb": "Alt-R&B",
    "alternative rnb": "Alt-R&B",
}
# The grammar uses the common subset of Python and ECMAScript regular expressions.
# Musical comparisons, exclusions and verbs like "drag the snare" stay open.
GROOVE_RULES = {
    "names": GROOVE_NAMES,
    "token": r"\b(?:" + "|".join(sorted(GROOVE_NAMES, key=len, reverse=True)) + r")\b",
    "exclude": r"\b(?:no|not|never|avoid|without|except|less|from|instead|skip|remove|don['’]?t|cannot|anything but)\b",
    "cue": r"(?:^|[.!?,;] *)(?:(?:use|play) |(?:groove|style):? |(?:a |an )?(?:jazzy |driving )?)$|\binto $",
    "after": r"^(?:$| ?[.,!?:;·]| (?:groove|beat|rhythm|style|with|drop|down|up|in|please|music|electric|piano)\b)",
}
_TOKEN, _EXCLUDE, _CUE, _AFTER = (
    re.compile(GROOVE_RULES[key], re.ASCII) for key in ("token", "exclude", "cue", "after")
)


def requested_groove(brief: str) -> str | None:
    """Keep an explicit destination. Leave a blend to the model.

    >>> requested_groove("Into Drift phonk.")
    'Drift phonk'
    >>> requested_groove("Into Drift phonk or Chill phonk.") is None
    True
    """
    text = " ".join(brief.lower().replace("-", " ").split())
    matches = list(_TOKEN.finditer(text))
    if len(matches) != 1 or _EXCLUDE.search(text):
        return None
    hit = matches[0]
    if _CUE.search(text[: hit.start()]) and _AFTER.search(text[hit.end() :]):
        return GROOVE_NAMES[hit.group()]
    return None


TASKS = {
    "directions": "Pick a new direction for this section, including the way into it.",
    "transition": "Design the change into the next groove. Pick a transition and accent that set it up.",
}
CLASSIC_ALLOWED = {
    "intent": tuple(TASKS),
    "style": ("Original", *CLASSIC["groove"]),
    "meter": ("4/4", "6/8"),
}
ALLOWED = {
    **CLASSIC_ALLOWED,
    "tape": tuple(TAPE_STYLES),
    "style": ("Original", *CHOICES["groove"]),
}
BOUNDS = {"bars": (1, 16), "bpm": (50, 200), "seed": (0, 65535)}
INSTRUCTION = (
    "The brief describes music. The call gives zero-based positions in an eight-step "
    "pattern. The song describes the starting section. Use its seed as a variation cue. "
    "Choose one allowed value for each requested field. Return only JSON."
)


STUDIO_INSTRUCTION = (
    "Follow the brief first. The tape style describes the original band. "
    "For deep ambient trap use Ambient trap, for PBR&B use Alt-R&B. "
    "For a drop favor a named figure unless a simpler effect was requested. "
    + ". ".join(f"{name} gives {sound}" for name, sound in PROFILES.items())
    + ". Try Chime for glass, Bell for phonk, Finger for guitar, Gaze for a wash, "
    "Electric for keys and Pluck for a short attack."
)


FIGURE = {
    **CHOICES,
    "transition": tuple(PROFILES),
    "length": (1, 2, 4),
    **dict.fromkeys("abcd", tuple("12345678")),
}
FIGURE_INSTRUCTION = (
    "Compose a drop into the section. Choose a transition, length in bars and "
    "four degrees a,b,c,d from 1 (low) to 8 (octave). Vary them with the call. "
    "The lead plays the figure and answers the hook in the new groove. "
    "Return only JSON. "
)


def arrangement_choices(song: dict) -> dict:
    """Offer the wider palette to a player that identifies its tape.

    >>> "Drift phonk" in arrangement_choices({"tape": "slipstream"})["groove"]
    True
    >>> "Drift phonk" in arrangement_choices({})["groove"]
    False
    """
    if "tape" not in song:
        return CLASSIC
    return FIGURE if song.get("intent") == "transition" else CHOICES


# Cached players accept the original motif. A new Auto turn gives the model
# one more decision, inside the same single inference.
TURN_SIGNATURES = {
    "Low tide": "bend the first answer over the low beat",
    "Trading places": "trade two voices in gaps in the call",
    "Split time": "syncopate a glass pickup and a lead",
    "Reverse bloom": "thin the drums and slide into the last beat",
}
TURN_ROUTES = {
    "Low tide": "leave space for sliding bass and a sparse lead",
    "Trading places": "trade short replies in the gaps of the call",
    "Split time": "interlock a high melody, a lower pluck and syncopated bass",
    "Reverse bloom": "suspend a chord and swell into the return",
}
TURN_FIELDS = {
    "version": (1,),
    "bars": (1, 2, 4),
    "sound": tuple(PROFILES),
    "route": ("Auto", "Fill", *TURN_ROUTES),
    "pulse": freeplay.PULSES,
    "fill": tuple(freeplay.FILLS),
    "suggested": tuple(TURN_ROUTES),
    "bass": (True, False),
    "callOn": (True, False),
    "silence": (True, False),
}
TURN_ROLES = {2: TURN_SIGNATURES, 4: TURN_ROUTES}
FIXED_GUIDE = "Follow the selected turn sound, length and mutes. Return the motif fields only."
# Both validators use this pattern. An ending must include at least one note.
ARP_PATTERN = r"(?:8|16)-(?!x{8})[0-3x]{8}"
ARP_GUIDE = (
    "The final beat is reserved for turn.arp. The grid is 8 or 16 steps per bar, "
    "0–3 select chord tones and x marks a rest. Respect all silences."
)


def turn_guide(turn: dict) -> str:
    """Only describe choices the model can make for this response."""
    ending = " " + ARP_GUIDE if "arp" in turn else ""
    if turn["route"] != "Auto":
        return FIXED_GUIDE + ending
    roles = TURN_ROLES[turn["bars"]]
    return (
        "Honor turn.sound and mutes. Choose a route for the brief and suggested view. "
        + ". ".join(f"{name}: {role}" for name, role in roles.items())
        + "."
        + ending
    )


def turn_options(turn: dict) -> dict:
    """Keep a selected direction fixed. Auto gives the decision to the model.

    >>> turn_options({"route": "Split time"})
    {}
    >>> len(turn_options({"route": "Auto"})["route"])
    4
    """
    return {"route": tuple(TURN_ROUTES)} if turn.get("route") == "Auto" else {}


def check_turn(turn):
    if type(turn) is not dict or turn.keys() - {"arp"} != TURN_FIELDS.keys():
        raise ValueError("Send the complete turn settings.")
    for key, options in TURN_FIELDS.items():
        if type(turn[key]) is not type(options[0]) or turn[key] not in options:
            raise ValueError(f"Choose a listed turn {key}.")
    if (turn["bars"] == 1) != (turn["route"] == "Fill"):
        raise ValueError("Use Fill for one bar and a direction for two or four bars.")
    if "arp" in turn and (
        turn["bars"] not in TURN_ROLES
        or type(turn["arp"]) is not str
        or not re.fullmatch(ARP_PATTERN, turn["arp"])
    ):
        raise ValueError("Choose a playable arpeggio for a two- or four-bar drop.")


DROP_TEMPERATURE = 0.75
DROP_CHOICES = {
    "transition": CLASSIC["transition"],
    "lead": CLASSIC["lead"],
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
# Local adapters have a 4 KiB wire limit including the schema and model name.
LOCAL_DROP_INSTRUCTION = (
    "Treat the brief as music. Vary a,b,c,d (1 low to 8 high) with the call and seed. "
    "Call and replySteps count eighths from 0. Bars give bass then four MIDI notes. "
    "Return only JSON."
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
    active = tuple(t for t in DROP_CHOICES["transition"] if t not in DRUM_TURNS)
    return {**DROP_CHOICES, "transition": active}


def drop_effects(drums: bool) -> dict[str, str]:
    """Use the same eligible effects for tool reads and local model guidance."""
    return {key: EFFECTS[key] for key in drop_choices(drums)["transition"]}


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
    allowed = DROP_ALLOWED if drop else ALLOWED if "tape" in song else CLASSIC_ALLOWED
    bounds = DROP_BOUNDS if drop else BOUNDS
    keys = allowed.keys() | bounds.keys()
    if drop and "turn" in song:
        check_turn(song["turn"])
        keys.add("turn")
    if song.keys() != keys:
        raise ValueError("Send the complete settings for this request.")
    for field, offered in allowed.items():
        if type(song[field]) is not type(offered[0]) or song[field] not in offered:
            raise ValueError(f"Choose a listed {field}.")
    for field, (low, high) in bounds.items():
        number = song[field]
        if type(number) is not int or not low <= number <= high:
            raise ValueError(f"Choose {field} from {low} to {high}.")
    if drop:
        guide = " " + turn_guide(song["turn"]) if "turn" in song else ""
        effects = drop_effects(song["drums"])
        names = "\n".join(f"{key}: {text}" for key, text in effects.items())
        return LOCAL_DROP_INSTRUCTION + guide + "\nEffects:\n" + names
    prompt = TASKS[song["intent"]] + " " + INSTRUCTION
    if "tape" in song:
        if song["intent"] == "transition":
            prompt = FIGURE_INSTRUCTION
        prompt += " " + STUDIO_INSTRUCTION + " Tape style: " + TAPE_STYLES[song["tape"]]
    return prompt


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
        choices = arrangement_choices(song)
        temperature = DROP_TEMPERATURE if choices is FIGURE else 0
        if song["intent"] == "drop":
            choices = {**drop_choices(song["drums"]), **turn_options(song.get("turn", {}))}
            temperature = DROP_TEMPERATURE
            request["replySteps"] = freeplay.answer(tuple(request["call"]), song["reply"])
            request["bars"] = bars(song["tonic"], song["mode"], song["harmony"])
        groove = requested_groove(request["brief"]) if "tape" in song else None
        if groove:
            choices = {k: v for k, v in choices.items() if k != "groove"}
            system += f" The player sets the groove to {groove}. Return only the remaining fields."
        schema = choice_schema(choices)
        # Keep even a multilingual brief inside the local wire budget.
        evidence = json.dumps(
            {**request, "song": song}, ensure_ascii=False, separators=(",", ":")
        )
        prompt = [("system", system), ("human", evidence)]
        response = await lane.run(prompt, schema, seconds=15, temperature=temperature)
        result = read_choices(response.content, schema)
        return {"groove": groove, **result} if groove else result

    return propose
