"""Build an offline starting page and its players in rehearsals/."""

import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from . import duet, freeplay, glyphs, listening, sketch, voicing, workers
from .arrangement import render, samples
from .band import instruments
from .export import link_home, page, publish, wav
from .identity import icon_links, install_identity
from .launcher import build_environment, private_directory
from .reading import guides
from .routes import asset_url
from .session_store import ORIGINAL
from .suggestion import Request, matches, propose
from .topics import TOPICS

ROOMS = {
    "freeplay": ("Free Play", "Tap a rhythm, hear a reply and turn the loop into a song."),
    "listening": ("Hear the pickup", TOPICS["listening"].card),
    "phase": ("Crossing point", TOPICS["phase"].card),
    "voicing": ("Hold the common tones", TOPICS["voicing"].card),
    "interlock": ("Interlock", TOPICS["interlock"].card),
    "stream": ("First note in", TOPICS["stream"].card),
    "arpeggio": ("Turnaround", TOPICS["arpeggio"].card),
    "modulation": ("Signal rack", TOPICS["modulation"].card),
    "relay": ("Who plays next?", TOPICS["relay"].card),
    "atlas": ("Note Atlas", TOPICS["atlas"].card),
    "windows": ("Tape windows", TOPICS["windows"].card),
    "tapes": ("Film tapes", TOPICS["tapes"].card),
    "families": ("Build an instrument", TOPICS["families"].card),
    "routing": ("Who gets the fill?", TOPICS["routing"].card),
    "patchbay": ("Double Take · Patch bay", TOPICS["patchbay"].card),
    "afterglow": ("Afterglow", TOPICS["afterglow"].card),
    "duet": ("Trade phrases", TOPICS["duet"].card),
    "decisions": ("Follow a choice", TOPICS["decisions"].card),
    "patterns": ("Pattern studio", TOPICS["patterns"].card),
    "soundscapes": ("Four soundscapes", TOPICS["soundscapes"].card),
    "sketch": ("Write a piece", TOPICS["sketch"].card),
    "window-seat": ("Window Seat", TOPICS["studio"].card),
    "selector": ("Lists and cubes", TOPICS["selector"].card),
    "rack": ("Studio rack · Glass delay", TOPICS["rack"].card),
    "seven": ("Seven", TOPICS["seven"].card),
    "one-space-left": ("One space left", TOPICS["queue"].card),
    "one-note-early": ("One note early", TOPICS["lesson"].card),
    "glyphs": ("Glyphs & Grooves", TOPICS["glyphs"].card),
}


SOURCE_MOODS = ((49, "push"), (57, "push"), (89, "sparse"), (93, "sparse"))
HOME_AUDIO = {
    name: f"home-audio/{name}.wav"
    for name in (*(str(bar) for bar, _ in SOURCE_MOODS), "original", "mirror", "held")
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
        path = HOME_AUDIO[name]
        content = wav(clip)
        if write_to is not None:
            publish(write_to / path, content)
        takes[name] = {"beats": beats, "audio": asset_url(path, content)}

    data, bank = instruments()
    bank = samples(bank)
    for source, mood in SOURCE_MOODS:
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


def arranger_guidance(*, local: bool, hosted: bool) -> str:
    """Show the arranger and its operating conditions for this edition."""
    if hosted:
        return (
            "<p>Choose <strong>Ask Cloudflare AI</strong> when it’s available to hear a "
            "reply to your rhythm. The site owner sets a daily limit for AI replies. "
            "Once the site reaches it, Cloudflare AI pauses for everyone until the limit resets.</p>"
        )
    if local:
        return "<p>Use <strong>Local AI studio</strong> to test an installed model.</p>"
    return ""


def progress(label: str, *, done=False):
    """Replace one terminal row at each build step. Keep piped logs readable."""
    if not sys.stderr.isatty() or os.environ.get("TERM") == "dumb" or os.environ.get("CI"):
        return
    try:
        width = max(1, min(72, os.get_terminal_size(sys.stderr.fileno()).columns - 1))
    except (OSError, ValueError):
        return
    line = label[:width].ljust(width)
    print("\r" + line, end="\n" if done else "", file=sys.stderr, flush=True)


def build(*, local=False, hosted=False):
    if local and hosted:
        raise ValueError("Choose one reply provider per build.")
    live = local or hosted
    desks = {
        "sketch": sketch.desk,
        "voicing": voicing.desk,
        "duet": duet.desk,
        "glyphs": glyphs.desk,
        "listening": listening.desk,
    }
    path = Path("rehearsals/index.html")
    rooms = (*ROOMS, "tour")
    for position, room in enumerate(rooms, 1):
        title, purpose = ROOMS.get(
            room, ("Film tour", "Follow the rhythm from a tap to a full arrangement.")
        )
        reel = "|/-\\"[(position - 1) % 4]
        progress(f"[({reel})==({reel})] {position:2}/{len(rooms)}  {title}")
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
            with private_directory("cts-room-") as work:
                subprocess.run(
                    [sys.executable, "-B", "-m", *command], check=True,
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    env=build_environment(work, Path(__file__).resolve().parents[1]),
                )
        summary = (
            f"<h2>{title}</h2><p>{purpose}</p>"
            '<p>Enable JavaScript to play and edit. <a href="developer.html">Read the studio guide</a>.</p>'
        )
        content = player.read_bytes().replace(b"Enable JavaScript to play this score.", summary.encode(), 1)
        publish(player, link_home(content, local=local, hosted=hosted))
    progress("Preparing AI Lab and guides…", done=True)
    data = comparisons(write_to=path.parent)
    guidance = arranger_guidance(local=local, hosted=hosted)
    home = page("home", data).replace(b"<!-- arranger guidance -->", guidance.encode(), 1)
    # The native controls in noscript play the same takes as the listening room.
    for name in ("49", "57"):
        home = home.replace(
            f'src="{HOME_AUDIO[name]}"'.encode(),
            f'src="{data["clips"][name]["audio"]}"'.encode(),
        )
    publish(path, link_home(icon_links(home), local=local, hosted=hosted))
    install_identity(path.parent)
    guides(path.parent, local=local)
    print("Open the studio at", path.resolve().as_uri())


if __name__ == "__main__":
    build(hosted=sys.argv[1:] == ["--cloudflare"])
