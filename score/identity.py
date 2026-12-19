"""Install the studio artwork and optional public link preview."""

import argparse
import hashlib
import re
from html import escape, unescape
from pathlib import Path

from .export import WEB, publish
from .routes import asset_url

ICONS = ("favicon.svg", "favicon-32.png", "apple-touch-icon.png")
SOCIAL = "social.png"
PREVIEW_START = "<!-- preview -->"
PREVIEW_TITLE = "Code to Score · Explore code through music"
PREVIEW_DESCRIPTION = "Make music in your browser and hear how Python rules and AI decisions shape what you play."
IMAGE_ALT = (
    "Code to Score. A cassette labeled infratone.org sits above eight steps. "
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
    origin,
    target,
    *,
    room="",
    title=PREVIEW_TITLE,
    description=PREVIEW_DESCRIPTION,
    guide="",
):
    route = f"{room}.html" if room else guide
    artwork = f"cards/{room}.png" if room else SOCIAL
    version = hashlib.sha256((target / artwork).read_bytes()).hexdigest()[:12]
    image = f"{origin}/identity/{artwork}?v={version}"
    alt = (
        f"{title}. A musical diagram and its rhythm in colored steps."
        if room
        else IMAGE_ALT
    )
    touch = ""
    if room or guide:
        icon = asset_url(
            "identity/apple-touch-icon.png", (target / "apple-touch-icon.png").read_bytes()
        )
        relative = "../" * route.count("/") + icon
        touch = f'\n<link rel="apple-touch-icon" sizes="180x180" href="{relative}">'
    return f"""<link rel="canonical" href="{origin}/{route}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Code to Score">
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
<meta name="twitter:image:alt" content="{escape(alt)}">{touch}"""


def guide_previews(site: Path, origin: str):
    """Share the public guide, independent of the selected example or song."""
    descriptions = {
        "developer.html": "Explore the studio source, run a local model and compare recorded decisions.",
        "planning/ai-systems-service-blueprint.html": "Trace a request through retrieval, tool permissions, model selection and evaluation.",
        "planning/song-guide.html": "See how a saved song describes timing, tracks and effects in JSON.",
    }
    origin = public_origin(origin)
    for page in site.rglob("*.html"):
        path = page.relative_to(site).as_posix()
        if path not in descriptions and not path.endswith(".md.html"):
            continue
        html = page.read_text(encoding="utf8")
        title = html.partition("<title>")[2].partition("</title>")[0]
        if not title:
            raise ValueError(f"Give {path} a public title.")
        tags = preview(
            origin,
            site / "identity",
            guide=path,
            title=unescape(title),
            description=descriptions.get(
                path,
                "Read the studio guide and follow its examples in the source repository.",
            ),
        )
        publish(page, preview_content(html, tags).encode())


def install_identity(site: Path, origin: str | None = None, *, rooms=None):
    """Copy only the published assets. Generate crawler tags in the HTML at build time."""
    if origin is not None:
        origin = public_origin(origin)
    target = site / "identity"
    if target.is_symlink():
        raise ValueError("Use a local identity folder for the studio artwork.")
    assets = (*ICONS, SOCIAL) if origin else ICONS
    for relative in (Path("robots.txt"), *(Path("identity") / name for name in assets)):
        source = WEB / relative
        if source.is_symlink():
            raise ValueError(f"Restore the original {relative} before building the studio.")
        publish(site / relative, source.read_bytes())

    set_preview(site / "index.html", preview(origin, target) if origin else "")
    if origin and rooms:
        tour = (
            "Film tour",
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


def public_preview(relative: str) -> bool:
    return relative == f"identity/{SOCIAL}" or relative.startswith("identity/cards/")


def portable_page(data: bytes) -> bytes:
    """A dual build can include a public origin for its Node sibling."""
    if PREVIEW_START.encode() not in data:
        return data
    return preview_content(data.decode(), "").encode()


def set_preview(page: Path, tags: str):
    """Update the page head in place, including when a release changes its public origin."""
    content = page.read_text(encoding="utf8")
    publish(page, preview_content(content, tags).encode())


def preview_content(content: str, tags: str) -> str:
    """Use the same head slot when adding public tags or clearing them for disk."""
    start, end = PREVIEW_START, "<!-- /preview -->"
    if start not in content and "</title>" in content:
        content = content.replace("</title>", f"</title>\n{start}{end}", 1)
    before, found, tail = content.partition(start)
    _, closed, after = tail.partition(end)
    if not found or not closed:
        raise ValueError("Give the page a title and a complete preview slot.")
    return f"{before}{start}\n{tags}\n{end}{after}"
