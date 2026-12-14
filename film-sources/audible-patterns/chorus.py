"""A solo needs a separate lead fader. Each scene saves what was audible then.

>>> chorus = new_mix()
>>> solo = chorus.copy()
>>> solo["lead"] is chorus["lead"]
True
>>> solo["lead"] = solo["lead"].copy()
>>> solo["lead"] == chorus["lead"]
True
>>> solo["lead"] is chorus["lead"]
False
"""

from dataclasses import dataclass
from inspect import getsource


def new_mix():
    return {
        "lead": {"gain": 1},
        "bass": {"gain": 1},
    }


@dataclass(frozen=True)
class Scene:
    title: str
    emphasis: str
    hint: str
    code: str
    focus: int
    result: str
    section: str
    playing: str
    lead: int
    solo_lead: int | None
    linked: bool
    bass: int

    @property
    def audible_lead(self):
        return self.lead if self.playing == "chorus" else self.solo_lead


COPY = "solo = chorus.copy()"
MUTE = 'solo["lead"]["gain"] = 0'
SPLIT = 'solo["lead"] = solo["lead"].copy()'
CHECK = 'print(chorus["lead"]["gain"])'


def plan():
    chorus = new_mix()
    solo = None

    def shot(title, emphasis, hint, code, focus, result, section, playing="chorus"):
        return Scene(
            title,
            emphasis,
            hint,
            code,
            focus,
            str(result),
            section,
            playing,
            chorus["lead"]["gain"],
            solo["lead"]["gain"] if solo is not None else None,
            solo is not None and solo["lead"] is chorus["lead"],
            (chorus if playing == "chorus" else solo)["bass"]["gain"],
        )

    yield shot(
        "Who muted",
        "the chorus?",
        "Listen for the high melody over the bass.",
        getsource(new_mix),
        2,
        "Lead and bass",
        "hook",
    )
    yield shot(
        "Two",
        "channels",
        "Each channel has a dictionary for its settings.",
        'chorus = new_mix()\nprint(chorus["lead"])',
        1,
        chorus["lead"],
        "verse",
    )
    solo = chorus.copy()
    yield shot(
        "Make a",
        "solo mix",
        "A shallow copy gives us a new outer dictionary.",
        COPY + "\nprint(solo is chorus)",
        0,
        solo is chorus,
        "verse",
    )
    yield shot(
        "Follow the",
        "lead cables",
        "Both mixes still point to one lead dictionary.",
        'a = chorus["lead"]\nb = solo["lead"]\nprint(a is b)',
        2,
        solo["lead"] is chorus["lead"],
        "rise",
    )
    solo["lead"]["gain"] = 0
    yield shot(
        "Give the bass",
        "a solo",
        "Turn the lead down in the solo mix.",
        MUTE + '\nprint(solo["lead"])',
        0,
        solo["lead"],
        "hook",
        "solo",
    )
    yield shot(
        "Play the",
        "chorus",
        "Where did the melody go?",
        CHECK,
        0,
        chorus["lead"]["gain"],
        "hook",
    )
    yield shot(
        "One fader,",
        "two mixes",
        "The edit changed the dictionary they share.",
        'print(a["gain"], b["gain"])',
        0,
        f"{chorus['lead']['gain']} {solo['lead']['gain']}",
        "break",
    )
    chorus = new_mix()
    solo = chorus.copy()
    yield shot(
        "Restore the",
        "melody",
        "Start again with both channels up.",
        "chorus = new_mix()\n" + COPY + "\n" + CHECK,
        0,
        chorus["lead"]["gain"],
        "hook",
    )
    solo["lead"] = solo["lead"].copy()
    yield shot(
        "Copy just",
        "the lead",
        "Replace the solo’s lead settings with a copy.",
        SPLIT + '\nprint(solo["lead"])',
        0,
        solo["lead"],
        "rise",
    )
    yield shot(
        "Equal",
        "settings",
        "The two dictionaries hold the same values.",
        'a = chorus["lead"]\nb = solo["lead"]\nprint(a == b)',
        2,
        solo["lead"] == chorus["lead"],
        "verse",
    )
    yield shot(
        "Separate",
        "faders",
        "Do both names still point to the same object?",
        'a = chorus["lead"]\nb = solo["lead"]\nprint(a is b)',
        2,
        solo["lead"] is chorus["lead"],
        "rise",
    )
    solo["lead"]["gain"] = 0
    yield shot(
        "Mute the",
        "solo lead",
        "Only the solo’s fader moves this time.",
        MUTE + '\nprint(solo["lead"])',
        0,
        solo["lead"],
        "hook",
        "solo",
    )
    yield shot(
        "Bring back",
        "the chorus",
        "The original lead still plays at full gain.",
        CHECK,
        0,
        chorus["lead"]["gain"],
        "hook",
    )
    yield shot(
        "What about",
        "the bass?",
        "The bass settings still belong to both mixes.",
        'print(solo["bass"] is\n      chorus["bass"])',
        0,
        solo["bass"] is chorus["bass"],
        "bridge",
    )
    chorus = new_mix()
    solo = chorus.copy()
    solo["lead"]["gain"] = 0
    yield shot(
        "Replay the",
        "shared edit",
        "A shallow copy leaves one lead fader.",
        "chorus = new_mix()\n" + COPY + "\n" + MUTE + "\n" + CHECK,
        2,
        chorus["lead"]["gain"],
        "hook",
    )
    chorus = new_mix()
    solo = chorus.copy()
    solo["lead"] = solo["lead"].copy()
    solo["lead"]["gain"] = 0
    yield shot(
        "Replay the",
        "separate edit",
        "Copy the channel you plan to change.",
        "chorus = new_mix()\n" + COPY + "\n" + SPLIT + "\n" + MUTE + "\n" + CHECK,
        2,
        chorus["lead"]["gain"],
        "hook",
    )
    yield shot(
        "Bass",
        "solo",
        "The solo mix keeps the lead down.",
        'print(solo["lead"]["gain"])',
        0,
        solo["lead"]["gain"],
        "finale",
        "solo",
    )
    yield shot(
        "Full",
        "chorus",
        "The melody returns with the original mix.",
        'print(chorus["lead"]["gain"],\n      chorus["bass"]["gain"])',
        0,
        f"{chorus['lead']['gain']} {chorus['bass']['gain']}",
        "finale",
    )
