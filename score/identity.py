"""Install the studio artwork and optional public link preview."""

import argparse
import hashlib
import re
from html import escape
from pathlib import Path

from .export import WEB, publish

ASSETS = ("favicon.svg", "favicon-32.png", "apple-touch-icon.png", "social.png")
PREVIEW_TITLE = "Code to Score · Learn Python through music"
PREVIEW_DESCRIPTION = (
    "Move a pluck, change the order of two functions or hear a simulated AI reply "
    "miss the last beat."
)
IMAGE_ALT = (
    "Code to Score. The Window Seat cassette sits above eight steps. "
    "Three mint circles mark the plucks at positions 1, 4 and 7."
)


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


def preview(origin: str, target: Path) -> str:
    version = hashlib.sha256((target / "social.png").read_bytes()).hexdigest()[:12]
    image = f"{origin}/identity/social.png?v={version}"
    return f"""<link rel="canonical" href="{origin}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Driftframe Studios">
<meta property="og:title" content="{escape(PREVIEW_TITLE)}">
<meta property="og:description" content="{escape(PREVIEW_DESCRIPTION)}">
<meta property="og:url" content="{origin}/">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{escape(IMAGE_ALT)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(PREVIEW_TITLE)}">
<meta name="twitter:description" content="{escape(PREVIEW_DESCRIPTION)}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{escape(IMAGE_ALT)}">"""


def install_identity(site: Path, origin: str | None = None):
    """Copy only the published assets. Generate crawler tags in the HTML at build time."""
    if origin is not None:
        origin = public_origin(origin)
    target = site / "identity"
    if target.is_symlink():
        raise ValueError("Use a local identity folder for the studio artwork.")
    for name in ASSETS:
        source = WEB / "identity" / name
        if source.is_symlink():
            raise ValueError(f"Restore the original {name} before building the studio.")
        publish(target / name, source.read_bytes())

    home = site / "index.html"
    before, start, tail = home.read_text(encoding="utf8").partition("<!-- preview -->")
    old, end, after = tail.partition("<!-- /preview -->")
    if not start or not end:
        raise ValueError("Restore the preview slot in the studio home page.")
    tags = preview(origin, target) if origin else ""
    if old.strip() != tags:
        publish(home, f"{before}{start}\n{tags}\n{end}{after}".encode())
