"""Build an offline starting page and its players in rehearsals/."""

import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from . import duet, freeplay, listening, sketch, voicing, workers
from .arrangement import render, samples
from .band import instruments
from .export import link_home, page, publish, wav
from .identity import install_identity
from .reading import guides
from .session_store import ORIGINAL
from .suggestion import Request, matches, propose

ROOMS = {
    "freeplay": (
        "Free Play",
        "Write a call and build an eight-bar arrangement around the gaps.",
    ),
    "listening": (
        "Hear the pickup",
        "Compare two arrangers and hear what changes when a phrase drops out of search.",
    ),
    "phase": (
        "Crossing point",
        "Turn three notes against four beats and find the next shared downbeat.",
    ),
    "voicing": (
        "Hold the common tones",
        "Keep three notes in place, change the fourth and trace the answer to its source.",
    ),
    "interlock": (
        "Interlock",
        "Give two players the same queue and hear which notes miss their beats.",
    ),
    "stream": (
        "First note in",
        "Hear when a streamed note is ready and when the whole phrase can start.",
    ),
    "arpeggio": (
        "Turnaround",
        "Break a chord into notes and decide whether a rest spends a step.",
    ),
    "modulation": (
        "Signal rack",
        "Turn queue depth into a filter sweep and change the drum feel.",
    ),
    "relay": (
        "Who plays next?",
        "Route four phrases, wait for a duet and retry a snare edit.",
    ),
    "atlas": (
        "Note Atlas",
        "Trace a note through a collection, find a missing ending and play a tree or a graph.",
    ),
    "windows": (
        "Tape windows",
        "Drag a four-note frame across a bar line and hear the ending a search can miss.",
    ),
    "tapes": (
        "Film tapes",
        "Play a study from each film, compare alternate takes and move a part into a new meter.",
    ),
    "families": (
        "Build an instrument",
        "Replace a lead or a whole family, then hear which settings two copies share.",
    ),
    "routing": (
        "Who gets the fill?",
        "Route one trigger to a bass, pad or rest and restore the previous arrangement.",
    ),
    "patchbay": (
        "Double Take",
        "Reorder a gate and delay, patch an instrument and hear how long its echoes last.",
    ),
    "afterglow": (
        "Afterglow",
        "Play the full 2:40 Super Reel Encore, follow the arpeggio or blend in wobble, shoegaze and glitch.",
    ),
    "duet": ("Trade phrases", "Record on five pads and play a harmony."),
    "decisions": ("Follow a choice", "Hear which notes an elif skips."),
    "patterns": ("Pattern studio", "Build a loop or reshape it in Python."),
    "soundscapes": ("Four soundscapes", "Edit a passage of a complete song."),
    "sketch": ("Write a piece", "Arrange eight bars from a brief."),
    "window-seat": ("Window Seat", "Rotate a rhythm against the guitar."),
    "selector": ("Lists and cubes", "Play the oldest or newest note first."),
    "rack": ("Studio rack", "Turn a delay dial and compare takes."),
    "seven": ("Seven", "Move the pickup in a 7/8 loop."),
    "one-space-left": ("One space left", "Try a full queue at the next beat."),
    "one-note-early": ("One note early", "Edit a list that a player still holds."),
}


def admitted(ready_ms: int):
    """Reserve 90 ms before bar three of this 120 BPM rehearsal.

    >>> admitted(3909), admitted(3910)
    (True, False)
    """
    return ready_ms < round(workers.JAM_CUTOFF * 1000)


def comparisons(*, write_to: Path | None = None):
    """Describe the choices. During a build, save each take beside the player."""
    takes = {}

    def record(name, beats, clip):
        path = f"home-audio/{name}.wav"
        if write_to is not None:
            publish(write_to / path, wav(clip))
        takes[name] = {"beats": beats, "audio": path}

    data, bank = instruments()
    bank = samples(bank)
    for source, mood in ((49, "push"), (57, "push"), (89, "sparse"), (93, "sparse")):
        req = Request("listen", 0, 9, mood)
        take = propose(req, ORIGINAL, matches(req), json.dumps({"source_bar": source}))
        part = take.score[4]
        clip = render(
            {**data, "patterns": [asdict(part)], "bars": data["bars"][8:10]}, bank
        )
        record(str(source), part.plucks, clip)
    original = ORIGINAL[4]
    kept = render(
        {**data, "patterns": [asdict(original)], "bars": data["bars"][8:10]}, bank
    )
    record("original", original.plucks, kept)
    voices = duet.instruments()
    reply = workers.answer("echo", "mirror")
    for name, notes in (("mirror", reply), ("held", [])):
        record(name, [step - 16 for step, _ in notes], workers.clip(voices, notes))
    return {
        "guides": {
            k: f"score/{k}.md.html"
            for k in ("ranking", "context", "duet", "workers", "tools")
        },
        "rooms": ROOMS,
        "clips": takes,
        "arrival": {ms: "mirror" if admitted(ms) else "held" for ms in (3800, 3910, 4060)},
    }


def introduction(*, local: bool, hosted: bool) -> str:
    """Name the available arranger in the HTML the browser paints first."""
    if hosted:
        return (
            "Tap a rhythm and try the browser rules. Choose “Ask Cloudflare AI” to send "
            "your brief, sound palette and rhythm to Cloudflare Workers AI. "
            "Recordings stay in your browser."
        )
    if local:
        return (
            "Tap a rhythm. Choose Ask local AI for an answer from the model selected "
            "on this computer, or use the offline rules."
        )
    return "Write your part and hear a rule-based answer. Start the local Python studio to ask AI."


def build(*, local=False, hosted=False):
    if local and hosted:
        raise ValueError("Choose one reply provider per build.")
    live = local or hosted
    desks = {
        "sketch": sketch.desk,
        "voicing": voicing.desk,
        "duet": duet.desk,
        "listening": listening.desk,
    }
    path = Path("rehearsals/index.html")
    for room in (*ROOMS, "tour"):
        command = {
            "window-seat": ("score", "window-seat"),
            "one-note-early": ("score", "one-note-early"),
            "one-space-left": ("score.queue_study",),
        }.get(room, ("score." + room,))
        player = path.with_name(room + ".html")
        if room == "freeplay":
            freeplay.publish_desk(local=live)
        elif room in desks:
            publish(player, desks[room](local=live))
        else:
            subprocess.run([sys.executable, "-B", "-m", *command], check=True)
        publish(player, link_home(player.read_bytes(), local=local, hosted=hosted))
    data = comparisons(write_to=path.parent)
    intro = introduction(local=local, hosted=hosted)
    home = page("home", data).replace(b"<!-- agency -->", intro.encode(), 1)
    publish(path, link_home(home, local=local, hosted=hosted))
    install_identity(path.parent)
    guides(path.parent)
    print(path.resolve().as_uri())


if __name__ == "__main__":
    build(hosted=sys.argv[1:] == ["--cloudflare"])
