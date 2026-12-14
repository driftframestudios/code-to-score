"""Find a film's original source, musical decision and local rehearsal route."""

import argparse
import json
from dataclasses import dataclass

ROOT = "https://github.com/driftframestudios/human-ai-systems-exemplars/blob"
HANDOFF = "84e2493842a883d54a33909728300f8b938a4bbc"
COLLECTION = "66c659122313516f1e2eeba712c43409f60e1ced"
REVIEW = "96c029a75800728fdcc8c503709299e085560ea6"
PLAIN = ("", "--plain")


@dataclass(frozen=True)
class Tape:
    title: str
    symbol: str
    edit: str
    cue: str
    sound: str
    clock: str = "4/4 · 500 ms quarter"
    mixes: tuple[str, ...] = ("",)
    revision: str = COLLECTION
    local: str = ""


TAPES = {
    "lesson": Tape(
        "One note early",
        "remove",
        "Remove the eighth pitch from the shared list.",
        "At 17.75 s the dot returns to F♯ while the drum marker reaches slot 7. Restore E♯ at 31.75 s.",
        "Eight-note lead and half-time snare",
        revision=HANDOFF,
        local="python -m score one-note-early",
    ),
    "duet": Tape(
        "Two parts, one downbeat",
        "voices",
        "Move the glass from 1,4,7 to 0,3,6.",
        "Both rings light up on the downbeat. Try elif in Window Seat to suppress the pluck.",
        "Soft guitar, glass and two kits",
        local="python -m score window-seat",
    ),
    "loops": Tape(
        "When loops split",
        "compare",
        "Rotate the eight-note wheel and extend the tape to nine.",
        "The reels read 8 and 9 on the second downbeat, then both read 1.",
        "Strings, keys and bell",
    ),
    "answers": Tape(
        "Who answers first?",
        "duet",
        "Load A, B and C, then change the release end.",
        "The twin decks start with A and C. Each horn phrase keeps its internal order.",
        "Horn calls and replies",
    ),
    "space": Tape(
        "One space left",
        "take",
        "Offer C to two occupied slots. Wait, reject C or evict A.",
        "The tape shows A and B until a release or eviction. Waiting preserves A, B, C.",
        "A separate phrase for each admitted call",
        local="python -m score.queue_study",
    ),
    "hits": Tape(
        "Did the hit land?",
        "add",
        "Retry the snare with the same ticket K7, then use a fresh ID.",
        "The drum machine reserves beat 2 once. The new ID can use beat 4.",
        "Snare and fixed backing",
    ),
    "harmony": Tape(
        "The late harmony",
        "enter",
        "Change the lead revision after approving a two-bar answer.",
        "A stale reply leaves the lead alone. Check its entry on the scale display.",
        "Shoegaze glitch, acid trance or plucked lead and brass",
        mixes=("--mix shoegaze-glitch", "--mix acid-trance", "--mix original"),
    ),
    "ending": Tape(
        "Where did the ending go?",
        "cut",
        "Move four-note windows over GBEDBAGBDEGA by two.",
        "The tape reaches GBDE at offset 6. With a hop of four the window skips the ending.",
        "Picked lead, sliding bass and guitar wash",
    ),
    "echo": Tape(
        "Whose echo is it?",
        "echo",
        "After B♭–A♭, change home from G♭ to D♭.",
        "Include home in the key. The gold speaker answers with D♭ at 31 s.",
        "Anthem, seventh chords, house and borrowed chords",
    ),
    "beat": Tape(
        "Who gets the next beat?",
        "turn",
        "Rotate the ready players after each note.",
        "The horn finishes on turn 5, the bell on 6. Keys fill both remaining steps.",
        "Swing with keys, horn and bell",
    ),
    "circles": Tape(
        "Are we going in circles?",
        "decide",
        "Rotate DFAE toward EDFA with a bounded edit budget.",
        "The rotor can reach the target on its last edit. Check the goal before the budget.",
        "Mallet, swung breaks and acid bass",
    ),
    "takes": Tape(
        "Which take wins?",
        "totals",
        "Weight pitch twice as much as timing, then swap weights.",
        "Watch A lead at 32 s and B at 36 s. The same notes circle the targets.",
        "Vibraphone, guitar, two-step and house",
    ),
    "delays": Tape(
        "What did the average hide?",
        "peaks",
        "Move 240 ms from four equal waits to one attack.",
        "The tallest point moves. The average stays at 60 ms.",
        "Dub or nylon",
        "4/4 · 625 ms quarter",
        ("--mix dub", "--mix nylon"),
    ),
    "order": Tape(
        "Does the order matter?",
        "trace",
        "Swap snap and delay on a 460 ms attack.",
        "The rack moves its gold mark from 600 to 500 ms. Start at 560 for a different result.",
        "Halo or Velvet, each with a plain comparison",
        "Halo 4/4 · two bars. Velvet 6/8 · three bars. Both use 250 ms eighths.",
        ("--mix halo", "--mix halo --plain", "--mix velvet", "--mix velvet --plain"),
    ),
    "breakbeat": Tape(
        "Does the order matter? · Drum cut",
        "roll",
        "Apply the same delay to three returns.",
        "The gold drum roll moves from 600–900 to 500–800 ms. The bass holds steady.",
        "B minor breakbeat with kick, snare and hat fills",
    ),
    "chords": Tape(
        "Which notes belong together?",
        "plan",
        "Copy just the first chord before lowering E.",
        "Compare from 45 s. The first deck plays E at 45.5 s and the second plays E♭ at 48 s.",
        "Halo or plain keys",
        "5/4 · 500 ms quarter",
        PLAIN,
    ),
    "changes": Tape(
        "Which change survives?",
        "duet",
        "Merge two notes on beat five by part.",
        "The gold row plays both pitches. A single dictionary value kept just one.",
        "Separate lead or plain keys",
        "7/4 · 500 ms quarter",
        PLAIN,
    ),
    "revisions": Tape(
        "Who edited the old take?",
        "reapply",
        "Apply the melody from an old draft to revision 2.",
        "At 72 s the cassette keeps the new bass and the edited melody.",
        "Velvet or plain",
        "6/8 · 250 ms eighth",
        PLAIN,
    ),
    "drift": Tape(
        "Why did the drums drift?",
        "fixed",
        "Delay one hit with 800 ms of simulated work.",
        "The fourth drum lands at 2,050 ms. The fifth rejoins the bass at 2,500 ms.",
        "Electric shuffle or plain",
        "12/8 · 625 ms dotted quarter",
        PLAIN,
    ),
    "ties": Tape(
        "Which hit goes first?",
        "by_arrival",
        "Queue the echo switch before a hit at beat 3.",
        "The arrival number on the wheel preserves the switch. Listen from 60 s. The snare lands at 61 s and echoes 187.5 ms later.",
        "Half-time dub with brass or plain",
        mixes=PLAIN,
    ),
    "chorus": Tape(
        "Who muted the chorus?",
        "plan",
        "Copy the nested lead controls before muting the solo.",
        "Split the pink cable. At 60 s the chorus retains the melody.",
        "Synth waltz with two guitars or plain",
        "3/4 · 144 quarters per minute",
        PLAIN,
    ),
    "verses": Tape(
        "Why did the second verse vanish?",
        "shared",
        "Read ACDFEDCA twice from one generator.",
        "The second reader gets silence at 3.75 s. A fresh traversal restores the mallets.",
        "Garage, ambient trap, breakbeat and saw bass or plain",
        "4/4 · 128 quarters per minute",
        PLAIN,
    ),
    "pairing": Tape(
        "Why did the duet end early?",
        "checked",
        "Give FACED four accents and validate before playing.",
        "The pairing board shows no partial notes. Supply a default to recover D.",
        "Keys, strings, reed, guitar and saw or plain",
        "5 beats · 1 s per beat",
        PLAIN,
        REVIEW,
    ),
}

# The film modules predate a common naming convention.
STEMS = {
    "loops": "loop",
    "answers": "answer",
    "hits": "hit",
    "circles": "circle",
    "takes": "take",
    "delays": "delay",
    "chords": "chord",
    "changes": "change",
    "revisions": "revision",
    "ties": "tie",
    "verses": "verse",
    "pairing": "pair",
}


def describe(key):
    tape = TAPES[key]
    stem = STEMS.get(key, key)
    url = f"{ROOT}/{tape.revision}/audible-patterns"
    renderer = f"render_{key}.py"
    music = f"{stem}_music.py"
    picture = f"{stem}_picture.py"
    if key == "lesson":
        renderer, music, picture = "render.py", "music.py", "camera.py"
        options = ["renders/wide.mp4", "--portrait renders/portrait.mp4"]
    else:
        if key == "harmony":
            music = "harmony_mixes.py"
        options = [f"renders {flags}".strip() for flags in tape.mixes]
    return {
        "title": tape.title,
        "revision": tape.revision,
        "status": "Review in HASE #1138" if tape.revision == REVIEW else "Pinned",
        "operation": f"{key}.{tape.symbol}",
        "edit": tape.edit,
        "cue": tape.cue,
        "sound": tape.sound,
        "clock": f"{tape.clock} · {24 if key == 'lesson' else 48} fps · 48 kHz",
        "code": f"{url}/{key}.py",
        "picture": f"{url}/{picture}",
        "music": f"{url}/{music}",
        "renderer": f"{url}/{renderer}",
        "upstream": [f"python {renderer} {args}" for args in options],
        "credit": "Driftframe Studios · Audible Patterns",
        "license": f"{ROOT}/{tape.revision}/LICENSE",
        "studio": tape.local or "Transfer pending · #38",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", choices=TAPES, nargs="?")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.json:
        keys = [args.film] if args.film else TAPES
        print(
            json.dumps({key: describe(key) for key in keys}, ensure_ascii=False, indent=2)
        )
    elif args.film:
        for field, value in describe(args.film).items():
            if field == "upstream":
                print("Render in Audible Patterns")
                for command in value:
                    print(f"  {command}")
            else:
                print(f"{field.capitalize()} · {value}")
    else:
        for key, tape in TAPES.items():
            print(f"{key:12} {tape.title}")


if __name__ == "__main__":
    main()
