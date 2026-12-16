"""Install the studio artwork and optional public link preview."""

import argparse
import hashlib
import re
from html import escape
from pathlib import Path

from .export import WEB, publish
from .routes import asset_url

ICONS = ("favicon.svg", "favicon-32.png", "apple-touch-icon.png")
ASSETS = (*ICONS, "social.png")
PREVIEW_TITLE = "Code to Score · Learn Python through music"
PREVIEW_DESCRIPTION = (
    "Build a loop, change a Python pattern and hear the result. "
    "Play a duet or compare two arrangements."
)
IMAGE_ALT = (
    "Code to Score. The Window Seat cassette sits above eight steps. "
    "Three mint circles mark the plucks at positions 1, 4 and 7."
)


def icon_links(html: bytes) -> bytes:
    """Keep the relative path from each room to the shared artwork."""
    for name in ICONS:
        href = f"identity/{name}"
        link = f'{href}"'.encode()
        if link in html:
            url = asset_url(href, (WEB / href).read_bytes())
            html = html.replace(link, f'{url}"'.encode())
    return html


def public_origin(value: str) -> str:
    """Accept an HTTPS site root. Keep credentials, paths and query data out of previews."""
    domain = r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"
    if len(value) > 262 or not re.fullmatch(
        f"https://{domain}/?", value, re.ASCII | re.IGNORECASE
    ):
        raise argparse.ArgumentTypeError(
            "Use an HTTPS origin such as https://studio.example"
        )
    return value.lower().removesuffix("/")


def preview(
    origin, target, *, room="", title=PREVIEW_TITLE, description=PREVIEW_DESCRIPTION
):
    route = f"{room}.html" if room else ""
    artwork = f"cards/{room}.png" if room else "social.png"
    version = hashlib.sha256((target / artwork).read_bytes()).hexdigest()[:12]
    image = f"{origin}/identity/{artwork}?v={version}"
    alt = (
        f"{title}. A musical diagram and its rhythm in colored steps."
        if room
        else IMAGE_ALT
    )
    return f"""<link rel="canonical" href="{origin}/{route}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Driftframe Studios">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{origin}/{route}">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{escape(alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(title)}">
<meta name="twitter:description" content="{escape(description)}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{escape(alt)}">"""


def install_identity(site: Path, origin: str | None = None, *, rooms=None):
    """Copy only the published assets. Generate crawler tags in the HTML at build time."""
    if origin is not None:
        origin = public_origin(origin)
    target = site / "identity"
    if target.is_symlink():
        raise ValueError("Use a local identity folder for the studio artwork.")
    for relative in (Path("robots.txt"), *(Path("identity") / name for name in ASSETS)):
        source = WEB / relative
        if source.is_symlink():
            raise ValueError(f"Restore the original {relative} before building the studio.")
        publish(site / relative, source.read_bytes())

    set_preview(site / "index.html", preview(origin, target) if origin else "")
    if origin and rooms:
        tour = (
            "Studio tour",
            "Follow six Python decisions through the studio and hear each change.",
        )
        for room, (title, description) in {**rooms, "tour": tour}.items():
            source = WEB / "identity/cards" / f"{room}.png"
            if source.is_symlink() or not source.is_file():
                raise ValueError(
                    f"Render the missing {room} preview with tools/share-cards.cjs."
                )
            publish(target / "cards" / source.name, source.read_bytes())
            player = site / f"{room}.html"
            tags = preview(
                origin,
                target,
                room=room,
                title=title + " · Code to Score",
                description=description,
            )
            set_preview(player, tags)


def set_preview(page: Path, tags: str):
    """Update the page head in place, including when a release changes its public origin."""
    content = page.read_text(encoding="utf8")
    start, end = "<!-- preview -->", "<!-- /preview -->"
    if start not in content and "</title>" in content:
        content = content.replace("</title>", f"</title>\n{start}{end}", 1)
    before, found, tail = content.partition(start)
    _, closed, after = tail.partition(end)
    if not found or not closed:
        raise ValueError(f"Give {page.name} a title and a complete preview slot.")
    publish(page, f"{before}{start}\n{tags}\n{end}{after}".encode())
