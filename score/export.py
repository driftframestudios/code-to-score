"""Stage complete playable files beside their destination before publishing."""

import base64
import io
import json
import os
import re
import wave
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from .reference.lesson import RATE
from .routes import asset_url
from .topics import TOPICS

ROOT = Path(__file__).parent
WEB = ROOT / "web"


def pcm(audio):
    if not np.isfinite(audio).all() or np.max(np.abs(audio)) > 1:
        raise ValueError("Check the peak level before exporting.")
    return np.rint(audio * 32767).astype("<i2").tobytes()


def wav(audio):
    out = io.BytesIO()
    with wave.open(out, "wb") as stream:
        stream.setparams((2, 2, RATE, 0, "NONE", "PCM"))
        stream.writeframes(pcm(audio))
    return out.getvalue()


def encode(data):
    return base64.b64encode(data).decode("ascii")


def link_home(player: bytes, *, local=False, hosted=False) -> bytes:
    """Give complete studio exports a home link. Single-room files travel alone."""
    linked, found = re.subn(
        rb'<(div|strong) class="brand"><i[^>]*></i>[^<]+</\1>',
        b'<a class="brand" href="index.html" aria-label="Code to Score"><i aria-hidden="true"></i>Code to Score</a>',
        player,
        count=1,
    )
    if not found:
        raise ValueError("Include a studio brand in the room header.")
    record = (WEB / "record.html").read_bytes()
    if hosted:
        if b"<title>" not in linked:
            raise ValueError(
                "Give each studio room a title before marking its AI provider."
            )
        linked = linked.replace(
            b"<title>", b'<meta name="hosted-ai" content="cloudflare"><title>', 1
        )
    if local and not hosted and b"/* soundcheck */" in linked:
        linked = linked.replace(
            b"/* soundcheck */", (WEB / "soundcheck.js").read_bytes(), 1
        )
        linked = linked.replace(
            b"<!-- soundcheck -->", (WEB / "soundcheck.html").read_bytes(), 1
        )
        linked = linked.replace(
            b"</style>", (WEB / "soundcheck.css").read_bytes() + b"</style>", 1
        )
    if local or hosted:
        action = (
            b"Ask Cloudflare AI for a backing track"
            if hosted
            else b"Quick mix &amp; local AI"
        )
        record = record.replace(
            b"<!-- live request -->",
            b'<a data-section="request" href="freeplay.html#request">' + action + b"</a>",
        )
    return linked.replace(b"</main>", b"</main>\n" + record, 1)


def sample_reader():
    """One reader for a standalone desk and for a packed room's first bank."""
    return "".join(
        (WEB / name).read_text(encoding="utf8") + "\n" for name in ("rice.js", "samples.js")
    )


def page(name, data):
    """Add a computer science note to each instrument. Free Play includes Arrangement.

    >>> [b"Computer science" in page(room, {}) for room in ("afterglow", "freeplay")]
    [True, False]
    """
    # Keep the score inert even when a title contains an HTML closing tag.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    template = (WEB / f"{name}.html").read_text(encoding="utf8")
    # Keep keyboard and pointer input out of the page until the module finishes.
    opening = (WEB / "opening.html").read_text(encoding="utf8")
    if name == "home":
        # Keep the navigation and Free Play introduction in their final positions.
        template = template.replace("<!-- workbench -->", opening)
    else:
        header = template.index("<header>")
        template = template[:header] + opening + template[header:]
    style = (WEB / "base.css").read_text(encoding="utf8")
    shared_shelf = name in ("freeplay", "soundscapes")
    if shared_shelf or name in ("home", "patchbay", "rack", "studio"):
        # Include the grid before room overrides, even for tapes created by JavaScript.
        style += (WEB / "cassette-layout.css").read_text(encoding="utf8")
    style += (WEB / f"{name}.css").read_text(encoding="utf8")
    style += "\n" + (WEB / "opening.css").read_text(encoding="utf8")
    if shared_shelf:
        style += "\n" + (WEB / "cassette.css").read_text(encoding="utf8")
    script = (WEB / f"{name}.js").read_text(encoding="utf8")
    if name in ("freeplay", "sketch", "duet", "glyphs", "listening", "voicing"):
        style += "\n" + (WEB / "ai-wait.css").read_text(encoding="utf8")
        player = (WEB / "proposals.js").read_text(encoding="utf8")
        waiting = (WEB / "ai-wait.js").read_text(encoding="utf8")
        script = f"{waiting}\n{player}\n{script}"
    if name not in ("home", "tour", "freeplay"):
        topic = TOPICS[name]
        slot = "<!-- instrument intro -->"
        if template.count(slot) != 1:
            raise ValueError(f"Give {name} one instrument introduction.")
        template = template.replace(slot, escape(topic.intro), 1)
        label, url = topic.reference
        note = (
            '<footer class="cs-topic"><h2><span>Computer science</span> '
            f"{escape(topic.concept)}</h2><p>{escape(topic.comparison)}</p>"
            '<h3 id="at-work">Where this comes up</h3>'
            f'<p>{escape(topic.application)}</p><a href="{escape(url)}">{escape(label)}</a>'
            "</footer>"
        )
        template = template.replace("</main>", note + "\n</main>", 1)
        style += "\n" + (WEB / "topic.css").read_text(encoding="utf8")
        style += "\n" + (WEB / "handoff.css").read_text(encoding="utf8")
        script = (WEB / "handoff.js").read_text(encoding="utf8") + "\n" + script
    if name in ("home", "freeplay"):
        script = (WEB / "links.js").read_text(encoding="utf8") + "\n" + script
        script += "\n" + (WEB / "jumps.js").read_text(encoding="utf8")
    if name == "home":
        script += "\n" + (WEB / "tutorial.js").read_text(encoding="utf8")
        for module in ("room-art", "pilot-art"):
            script = (WEB / f"{module}.js").read_text(encoding="utf8") + "\n" + script
    if name == "tour":
        for module in ("tour-art.js", "tour-score.js"):
            script = (WEB / module).read_text(encoding="utf8") + "\n" + script
    if name == "freeplay":
        for panel, marker in (("song", "song"), ("lab", "evals")):
            template = template.replace(
                f"<!-- {marker} -->", (WEB / f"{panel}.html").read_text(encoding="utf8")
            )
            style += "\n" + (WEB / f"{panel}.css").read_text(encoding="utf8")
        style += "\n" + (WEB / "turn-art.css").read_text(encoding="utf8")
        modules = (
            "pilot-art",
            "gallery",
            "discoveries",
            "music-controls",
            "tape-tones",
            "tapes-bank",
            "song-score",
            "song-harmony",
            "song-colors",
            "song-drop",
            "loop-wheel",
            "turn-score",
            "turn-art",
            "performance",
            "song-audio",
            "song",
            "lab",
        )
        script = "\n".join(
            [*((WEB / f"{m}.js").read_text(encoding="utf8") for m in modules), script]
        )
    if name == "glyphs":
        script = (WEB / "tape-tones.js").read_text(encoding="utf8") + "\n" + script
    if name == "patterns":
        script = (WEB / "note.js").read_text(encoding="utf8") + "\n" + script
    if name in ("tour", "arpeggio", "freeplay", "home"):
        script = (WEB / "figure-wheel.js").read_text(encoding="utf8") + "\n" + script
    if name in (
        "freeplay",
        "windows",
        "routing",
        "tapes",
        "atlas",
        "relay",
        "arpeggio",
        "stream",
        "interlock",
        "voicing",
        "phase",
        "studio",
        "seven",
        "rack",
        "patterns",
        "selector",
        "soundscapes",
        "sketch",
        "duet",
        "glyphs",
        "decisions",
    ):
        script = (WEB / "transport.js").read_text(encoding="utf8") + "\n" + script
    for helper in ("playback.js", "paths.js"):
        script = (WEB / helper).read_text(encoding="utf8") + "\n" + script
    if name in ("freeplay", "patchbay"):
        script = sample_reader() + script
    return (
        template.replace("/* style */", style)
        .replace(
            "/* player */",
            script
            + '\ndocument.getElementById("preparing").dispatchEvent(new Event("studio-ready"));',
        )
        .replace("<!-- score -->", payload)
        .encode()
    )


def publish_bank(target: Path, content: bytes) -> str:
    """Link a player to the exact script written beside it."""
    publish(target, content)
    return asset_url(target.name, content)


def publish(target: Path, content: bytes, *, before_replace=None):
    """Expose only a closed, complete file. An interruption keeps the old take."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            if before_replace is not None:
                before_replace()
            os.replace(staged, target)
        finally:
            staged.unlink(missing_ok=True)
