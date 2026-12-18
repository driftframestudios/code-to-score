"""Share one Free Play pattern. Each comparison starts from the musician's link."""

import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit

from . import directions
from .freeplay import ARP_SHAPES, FILLS, MIX_HARMONIES, PULSES, TOUR_FIGURE, answer
from .freeplay import CHOICES as MODEL_CHOICES
from .gallery import GALLERY, LEADS, SCALES, TONICS
from .inference.replies import choice_schema
from .mix_trace import drop_chords, trace

ARRANGEMENT = {key: directions.ALLOWED[key] for key in ("tape", "intent")}
VIEWS = tuple(GALLERY)
CHOICES = {**MODEL_CHOICES, "harmony": tuple(MIX_HARMONIES)}
OPTIONS = {
    "pulse": PULSES,
    "fill": tuple(FILLS),
    **CHOICES,
    "palette": LEADS,
    "callLead": LEADS,
    "answerLead": LEADS,
    "tonic": TONICS,
    "mode": ("Original", *SCALES),
    "camera": VIEWS,
    "display": (*VIEWS, "auto"),
    "bassline": CHOICES["groove"],
}
BAD_LINK = "Copy the musical settings from the Free Play link, including the call."


def _query(text):
    if not isinstance(text, str) or not 0 < len(text) <= 2048 or not text.isprintable():
        raise ValueError(BAD_LINK)
    if "?" in text:
        url = urlsplit(text)
        if url.scheme and url.scheme not in ("https", "http", "file"):
            raise ValueError(BAD_LINK)
        if url.scheme in ("http", "https") and (not url.hostname or url.port == 0):
            raise ValueError(BAD_LINK)
        if url.username is not None or url.fragment not in ("", "free-play"):
            raise ValueError(BAD_LINK)
        if url.path.rsplit("/", 1)[-1] not in (
            "freeplay",
            "freeplay.html",
            "index.html",
            "",
        ):
            raise ValueError(BAD_LINK)
        text = url.query
    pairs = parse_qsl(
        text, strict_parsing=True, max_num_fields=len(OPTIONS) + 5, keep_blank_values=True
    )
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError(BAD_LINK)
    return values


def parse_mix(text):
    """Fill the player defaults for a link shared with a fixed call.

    >>> parse_mix("call=036")["reply"], parse_mix("call=01236")["reply"]
    ('Offbeats', 'Ripple')
    """
    try:
        values = _query(text)
    except ValueError:
        raise ValueError(BAD_LINK) from None
    if values.get("palette") == "Acid":
        values["palette"] = "Sweep"
    for part, key, default in (
        ("callFx", "camera", "duet"),
        ("answerFx", "display", "auto"),
    ):
        if (
            part in values
            and values[part] not in GALLERY.get(values.get(key, default), ())[2:]
        ):
            raise ValueError(BAD_LINK)
    call = values.pop("call", "")
    mute = values.pop("mute", "00000")
    if "arp" in values and not re.fullmatch(directions.ARP_PATTERN, values["arp"]):
        raise ValueError(BAD_LINK)
    if (
        not re.fullmatch("[0-7]{1,7}", call)
        or sorted(set(call)) != list(call)
        or not re.fullmatch("[01]{5}", mute)
        or any(
            value not in OPTIONS.get(key, ())
            for key, value in values.items()
            if key not in ("callFx", "answerFx", "arp")
        )
    ):
        raise ValueError(BAD_LINK)
    return {
        "call": call,
        "palette": "Glass",
        "camera": "duet",
        "display": "auto",
        "mute": mute,
        "harmony": "Turnaround",
        "direction": "bounce",
        "groove": "Two-step",
        "reply": "Ripple" if len(call) > 4 else "Offbeats",
        **values,
    }


def describe(mix):
    taps = tuple(map(int, mix["call"]))
    return {
        "mix": mix,
        "link": "freeplay.html?" + urlencode(mix),
        "answer_slots": list(answer(taps, mix["reply"])),
        "written": trace(mix),
    }


def read_mix(original, args):
    """Try one pattern over the same chords. Keep the musician's link intact.

    >>> original = describe(parse_mix("call=036"))
    >>> trial = read_mix(original, {"arp": "Lift"})
    >>> trial["mix"]["arp"], "arp" in original["mix"]
    ('8-0x13x213', False)
    >>> [(n["ms"], n["pitch"]) for n in trial["written"]["arp"][:2]]
    [(0, 66), (500, 68)]
    """
    if not args:
        return {**original, "choices": dict(CHOICES)}
    if args.keys() != {"arp"} or not isinstance(args["arp"], str):
        raise ValueError("Choose one arpeggio name or pattern.")
    pattern = ARP_SHAPES.get(args["arp"], args["arp"])
    if not re.fullmatch(directions.ARP_PATTERN, pattern):
        raise ValueError("Choose a listed shape or eight steps with at least one note.")
    mix = original["mix"] | {"arp": pattern}
    return {
        **describe(mix),
        "choices": dict(CHOICES),
        "original_link": original["link"],
        "chords": drop_chords(mix, 1, length=2)["passage"],
    }


def change(original, plan):
    """Report the first changed field in score order. Preserve every muted part."""
    if plan.keys() != CHOICES.keys() or any(
        plan[key] not in values for key, values in CHOICES.items()
    ):
        raise ValueError("Choose one listed value for each of the four controls.")
    mix = original["mix"]
    proposed = describe(mix | plan)
    pad, bass, drums, call, reply = (flag == "0" for flag in mix["mute"])
    audible = {
        "harmony": pad or bass or call or reply,
        "direction": reply,
        "groove": drums or (bass and "bassline" not in mix),
        "reply": reply and original["answer_slots"] != proposed["answer_slots"],
    }
    changed = [key for key in CHOICES if mix[key] != plan[key]]
    if not changed or any(not audible[key] for key in changed):
        raise ValueError("Change an audible part. Check the mutes and available gaps.")
    field = changed[0]
    proposed["first_change"] = {
        "field": field,
        "before": mix[field],
        "after": plan[field],
    }
    return proposed


def reply_options(original):
    """Keep only different attack patterns. One free step has one answer.

    >>> def options(call):
    ...     return [item["answer_slots"] for item in reply_options(describe(parse_mix("call=" + call)))]
    >>> options("036")
    [[7], [1, 2, 4, 5, 7]]
    >>> options("0123456")
    []
    """
    mix = original["mix"]
    if mix["mute"][4] == "1":
        return []
    plan = {key: mix[key] for key in CHOICES}
    seen = {tuple(original["answer_slots"])}
    proposals = []
    for rhythm in CHOICES["reply"]:
        slots = answer(tuple(map(int, mix["call"])), rhythm)
        if slots not in seen:
            proposals.append(change(original, plan | {"reply": rhythm}))
            seen.add(slots)
    return proposals


def read_arrangement(args):
    """Choose a transition to add four notes and a length to the section choices.

    >>> def lengths(intent):
    ...     tape = read_arrangement({"tape": "slipstream", "intent": intent})
    ...     return tape["style"], tape["choices"].get("length")
    >>> lengths("directions"), lengths("transition")
    (('Drift phonk', None), ('Drift phonk', (1, 2, 4)))
    """
    if args.keys() != ARRANGEMENT.keys() or any(
        args[key] not in offered for key, offered in ARRANGEMENT.items()
    ):
        raise ValueError("Choose a listed tape and either directions or transition.")
    return {
        **args,
        "style": directions.TAPE_STYLES[args["tape"]],
        "choices": dict(directions.arrangement_choices(args)),
        "profiles": dict(directions.PROFILES),
    }


def read_drop(mix, args):
    """Find the pickup in the last bar of a turn, even across the loop seam.

    >>> mix = parse_mix("call=036")
    >>> def landing(length):
    ...     move = read_drop(mix, {"bar": 8, "bars": length, "approach": 69})
    ...     return move["following"]["bar"], move["landing"]["pitch"]
    >>> landing(1), landing(4)
    ((1, 68), (4, 70))
    """
    bar, approach = args.get("bar"), args.get("approach")
    length = args.get("bars", 1)
    finish = args.get("finish", False)
    if type(length) is not int or length not in directions.TURN_FIELDS["bars"]:
        raise ValueError("Choose a length of 1, 2 or 4 bars.")
    if type(finish) is not bool or (finish and length == 1):
        raise ValueError("Use finish=true on a 2- or 4-bar turn to read the last beat.")
    if (
        args.keys() - {"bar", "bars", "approach", "finish"}
        or type(bar) is not int
        or not 1 <= bar <= 8
    ):
        raise ValueError("Choose a bar from 1 to 8 and an optional approach note.")
    if "approach" in args and (type(approach) is not int or not 0 <= approach <= 127):
        raise ValueError("Use a whole MIDI pitch from 0 to 127 for the approach.")
    result = drop_chords(mix, bar, approach, length=length, finish=finish)
    result["effects"] = directions.drop_effects(mix["mute"][2] == "0")
    if length > 1:
        result["directions"] = dict(directions.TURN_ROLES[length])
    return result


def mix_result(original, name, args):
    """Return the exact music allowed by one read-only operation."""
    if name == "read_mix":
        return read_mix(original, args)
    if name == "read_arrangement":
        return read_arrangement(args)
    if name == "read_drop":
        return read_drop(original["mix"], args)
    if name == "try_arrangement":
        return change(original, args)
    if name != "compare_replies" or args:
        raise ValueError("Choose a listed mix tool and check its inputs.")
    alternatives = reply_options(original)
    if alternatives:
        hint = "Play the options for the musician."
    elif original["mix"]["mute"][4] == "1":
        hint = "Ask the musician to unmute the answer."
    else:
        hint = "Ask the musician to free another step or change the contour."
    return {
        "alternatives": alternatives,
        "next": "audition" if alternatives else "ask_musician",
        "message": hint,
    }


def mix_server(query, *, dispatch=None):
    """Create a read-only server with a fixed mix and local comparison links."""
    from mcp import types
    from mcp.server import Server

    original = describe(parse_mix(query))
    annotations = types.ToolAnnotations(
        readOnlyHint=True, openWorldHint=False, destructiveHint=False
    )
    tools = [
        types.Tool(
            name="read_mix",
            description=(
                "Read the mix and choices. To compare one arpeggio against the original "
                "link, supply a shape name or pattern. The trial includes both links "
                "and the first two chords. Written notes give (eighth, MIDI) for two "
                "bars before effects. Kick and snare slots repeat each bar. Optional "
                "written.arp lists attacks by bar, zero-based sixteenth step, ms from "
                "the bar start, chord index and MIDI pitch. Muting the answer silences the arp."
            ),
            annotations=annotations,
            inputSchema={
                "type": "object",
                "properties": {
                    "arp": {
                        "type": "string",
                        "description": (
                            "A listed shape or 8- or 16- followed by eight chord indices "
                            "(0 to 3) or rests (x), including at least one note."
                        ),
                        "anyOf": [
                            {"enum": list(ARP_SHAPES)},
                            {"pattern": f"^{directions.ARP_PATTERN}$"},
                        ],
                    }
                },
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="read_arrangement",
            description=(
                "Read the tape’s original style, playable choices and transition sounds. "
                "Use loop for a Free Play pattern, directions for a section or transition "
                "for the change into it."
            ),
            annotations=annotations,
            inputSchema=choice_schema(ARRANGEMENT),
        ),
        types.Tool(
            name="read_drop",
            description=(
                "Choose the first bar and optionally a length in bars (default 1). "
                "Read permitted effects, the final chord and the next downbeat. "
                "For 2 or 4 bars, see the "
                "full progression and available directions. Set finish=true on those "
                f"turns to read the final beat of the shared arp (default {TOUR_FIGURE}) "
                "with its last sounding note tuned to the next chord. Add an approach "
                "pitch for a separate landing preview."
            ),
            annotations=annotations,
            inputSchema={
                "type": "object",
                "properties": {
                    "bar": {"type": "integer", "minimum": 1, "maximum": 8},
                    "bars": {
                        "type": "integer",
                        "enum": list(directions.TURN_FIELDS["bars"]),
                    },
                    "approach": {"type": "integer", "minimum": 0, "maximum": 127},
                    "finish": {"type": "boolean"},
                },
                "required": ["bar"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="compare_replies",
            description="Compare once per mix. Offer the returned links to the musician, or stop if no other rhythm fits.",
            annotations=annotations,
            inputSchema={"type": "object", "properties": {}, "additionalProperties": False},
        ),
        types.Tool(
            name="try_arrangement",
            description="Return a Free Play link for comparison with the shared mix.",
            annotations=annotations,
            inputSchema=choice_schema(CHOICES),
        ),
    ]

    async def list_tools(ctx, params):
        return types.ListToolsResult(tools=tools)

    async def call_tool(ctx, params):
        args = params.arguments or {}
        failed = False
        try:
            if dispatch is None:
                result = mix_result(original, params.name, args)
            else:
                result = await dispatch(params.name, args)
        except ValueError as error:
            failed = True
            result = {"code": "scope", "message": str(error)}
        return types.CallToolResult(
            isError=failed,
            structuredContent=result,
            content=[types.TextContent(text=json.dumps(result))],
        )

    return Server(
        "code-to-score-mix",
        version="1.0.0",
        on_list_tools=list_tools,
        on_call_tool=call_tool,
    )
