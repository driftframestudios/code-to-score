"""Publish only the studio readings named here. Leave local notes in the checkout."""

import json
import re
from html import escape
from pathlib import Path

from .export import WEB, publish
from .identity import icon_links

ROOT = WEB.parents[1]
AGENT_INDEX = "llms.txt"
SONG_GUIDE = "planning/song-guide.html"
SONG_EXAMPLE = "planning/example-song.json"
SONG_SCHEMA = "planning/song.schema.json"
READINGS = {
    "score": [
        "arpeggio",
        "windows",
        "context",
        "diagnostics",
        "duet",
        "ensemble",
        "exchange",
        "freeplay",
        "second_wind",
        "gateway",
        "glyphs",
        "interlock",
        "listening",
        "orchestrator",
        "phase",
        "note",
        "patterns",
        "ranking",
        "session",
        "stdio",
        "stream",
        "tools",
        "trace",
        "voicing",
        "workers",
        "tour",
        "tapes",
    ],
    "planning": [
        "agent",
        "engineering-evidence",
        "fitting-a-reply",
        "inference-and-music",
        "learning",
        "listen-before-routing",
        "local-model-trial",
        "local-reply",
        "retrieval",
        "visual-instruments",
    ],
    "docs": ["local-models", "setup", "transport", "development", "delivery", "cloudflare"],
    "runbooks": ["isolation"],
}
GUIDE_SOURCE = "https://github.com/driftframestudios/code-to-score/blob/main"


def approved(name: str) -> bytes:
    source = ROOT / name
    if source.resolve() != source or not source.is_file():
        raise ValueError(f"Restore the original reading at {name}.")
    return source.read_bytes()


def guides(site: Path, *, local=False):
    """Keep the reading room usable offline, including the blueprint links."""
    icon = icon_links(b'<link rel="icon" href="../identity/favicon.svg">').decode()
    for folder, names in READINGS.items():
        for name in names:
            reading = f"{folder}/{name}.md"
            text = escape(approved(reading).decode())
            first = text.partition("\n")[0]
            title = (
                first[2:] if first.startswith("# ")
                else escape(name.replace("-", " ").replace("_", " ").capitalize())
            )
            if reading == "runbooks/isolation.md":
                heading = "## Recover a stopped run"
                text = text.replace(
                    f"\n{heading}\n",
                    f'\n<span id="recover-a-stopped-run">{heading}</span>\n',
                    1,
                )
            source = escape(f"{GUIDE_SOURCE}/{reading}", quote=True)
            publish(
                site / folder / (name + ".md.html"),
                (
                    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    f"<title>{title} · Code to Score</title>"
                    f"{icon}"
                    "<style>body{background:#fff5da;color:#11182f;line-height:1.6;"
                    "margin:2rem auto;max-width:74ch;padding:0 1rem;font:18px Futura,Century Gothic,system-ui,sans-serif}"
                    "pre{white-space:pre-wrap;overflow-wrap:anywhere;font:1rem/1.6 monospace}</style></head><body>"
                    '<nav><a href="../index.html">Studio</a> · '
                    '<a href="../developer.html">Developer docs</a></nav>'
                    f"<main><h1>{title}</h1>"
                    '<p>This copy includes the guide and its examples in Markdown. '
                    'Use the paths in your checkout or '
                    f'<a href="{source}">open the formatted guide on GitHub</a>.</p>'
                    f"<pre>{text}</pre></main></body></html>"
                ).encode(),
            )
    blueprint = "planning/ai-systems-service-blueprint.html"
    publish(
        site / blueprint,
        re.sub(rb'href="([^"]+\.md)"', rb'href="\1.html"', approved(blueprint)),
    )
    sample = approved(SONG_EXAMPLE)
    publish(site / SONG_EXAMPLE, sample)
    publish(site / SONG_SCHEMA, approved(SONG_SCHEMA))
    # The guide must also open from a file URL, where fetch may be unavailable.
    data = json.dumps(json.loads(sample), ensure_ascii=True).replace("<", r"\u003c")
    tag = f'<script id="sample" type="application/json">{data}</script>'
    guide = approved(SONG_GUIDE).replace(b"<!-- example-song -->", tag.encode())
    publish(site / SONG_GUIDE, guide)
    developer = approved("score/web/developer.html")
    if local:
        developer = re.sub(
            rb"<!-- local model link -->.*?<!-- /local model link -->",
            b'<a href="freeplay.html#soundcheck">open Local AI studio in Free Play</a>',
            developer,
            count=1,
        )
    publish(site / "developer.html", icon_links(developer))
    for name in (AGENT_INDEX, "LICENSE", "score/reference/LICENSE"):
        publish(site / name, approved(name))
