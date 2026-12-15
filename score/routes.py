"""Give served pages stable addresses while keeping file exports portable."""

import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin


def asset_url(name: str, content: bytes) -> str:
    """Give each edition its own cache key while keeping the offline filename.

    >>> lead = asset_url("wind-lead-sounds.js", b"verse")
    >>> lead == asset_url("wind-lead-sounds.js", b"verse")
    True
    >>> lead == asset_url("wind-lead-sounds.js", b"verse + bridge")
    False
    """
    return f"{name}?v={hashlib.sha256(content).hexdigest()[:24]}"


def addresses(names):
    """Map only published pages to the paths shared by both servers.

    >>> addresses(["index.html", "score/duet.md.html", "sounds/bass.js"])
    {'/index.html': '/', '/score/duet.md.html': '/score/duet'}
    """
    paths = {}
    for name in names:
        if name.endswith(".html"):
            stem = name.removesuffix(".html").removesuffix(".md")
            paths["/" + name] = "/" if stem == "index" else "/" + stem
    if len(set(paths.values())) != len(paths):
        raise ValueError("Give each studio page a distinct address.")
    return paths


def served_page(data: bytes, name: str, paths: dict, origin=None) -> bytes:
    """Resolve local links before hashing. Keep fragments, queries and off-site links."""
    source = "/" + name
    text = data.decode().replace("<html ", "<html data-studio-routes ", 1)

    def link(match):
        target = urljoin(source, match[0])
        return paths.get(target, match[0])

    text = re.sub(r'(?<=href=")[\w./-]+\.html(?=["?#])', link, text)
    if origin:
        for marker in ('rel="canonical" href="', 'property="og:url" content="'):
            text = text.replace(marker + origin + source, marker + origin + paths[source])
    return text.encode()


def local_pages(site: Path, paths: dict):
    """Prepare the temporary loopback build. Keep the saved rehearsals untouched."""
    for source in paths:
        name = source[1:]
        file = site / name
        file.write_bytes(served_page(file.read_bytes(), name, paths))
