"""Share identical sounds across the rooms that use them in a portable build."""

import base64
import hashlib
import json
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

from .export import WEB

DATA = '<script type="application/json" id="data">'
MODULE = '<script type="module">'


def planes(pcm: bytes, channels: int) -> bytes:
    """Write low bytes then high bytes of changes within each channel.

    At frame two the left channel rises by one and the right falls by one.
    Interpreting interleaved stereo as mono would compare different instruments.

    >>> samples = bytes([1, 0, 9, 0, 2, 0, 8, 0])
    >>> list(planes(samples, 2))
    [1, 9, 1, 255, 0, 0, 0, 255]
    """
    if channels not in (1, 2) or len(pcm) % (2 * channels):
        raise ValueError("Use complete mono or stereo frames.")
    words = np.frombuffer(pcm, dtype="<u2")
    delta = words.copy()
    delta[channels:] -= words[:-channels]
    return delta.view("u1").reshape(-1, 2).T.tobytes()


def group(scores: dict[str, dict]):
    """Replace only known audio fields. Group each sound by its exact readers."""
    readers = defaultdict(set)
    sounds = {}

    def reference(text, channels):
        raw = base64.b64decode(text, validate=True)
        key = hashlib.sha256(bytes([channels]) + raw).hexdigest()
        readers[key].add(room)
        sounds[key] = (channels, raw)
        return "@pcm/" + key

    for room, score in scores.items():
        for bank in (score.get("bank", {}), *score.get("voices", {}).values()):
            for key in range(len(bank)) if isinstance(bank, list) else bank:
                bank[key] = reference(bank[key], 1)
        if room == "tour":
            for scene in score["scenes"]:
                for clip in scene["takes"]:
                    clip["audio"] = reference(clip["audio"], 2)
        if room in ("one-space-left", "one-note-early"):
            # Predict the WAV header as well. Reconstruction restores every byte.
            score["audio"] = reference(score["audio"], 2)

    groups = defaultdict(list)
    for key, (channels, raw) in sounds.items():
        groups[tuple(sorted(readers[key]))].append((key, channels, raw))
    return groups


def bundle(samples):
    """One compressed stream per group, readable from disk without fetch()."""
    index = []
    body = bytearray()
    for key, channels, raw in samples:
        index.append([key, channels, len(raw)])
        body.extend(planes(raw, channels))
    payload = base64.b64encode(zlib.compress(body, level=6)).decode("ascii")
    data = json.dumps([index, payload], separators=(",", ":"))
    return f"document.currentScript.dataset.bank = '{data}';\n".encode()


def compact(folder: Path):
    scores, pages = {}, {}
    for page in sorted(folder.glob("*.html")):
        source = page.read_text(encoding="utf8")
        head, sep, rest = source.partition(DATA)
        if not sep or MODULE not in rest:
            raise ValueError(f"Check the export template for {page.name}.")
        data, tail = rest.split("</script>", 1)
        scores[page.stem] = json.loads(data)
        pages[page.stem] = (head, tail)

    scripts = defaultdict(list)
    banks = folder / "sounds"
    banks.mkdir()
    for rooms, samples in group(scores).items():
        content = bundle(samples)
        name = hashlib.sha256(content).hexdigest()[:24] + ".js"
        (banks / name).write_bytes(content)
        for room in rooms:
            scripts[room].append(f'<script data-bank src="sounds/{name}"></script>')

    loader = (WEB / "unpack.js").read_text(encoding="utf8")
    for room, tags in scripts.items():
        head, tail = pages[room]
        head = head.replace('data-banks="0"', f'data-banks="{len(tags)}"', 1)
        data = json.dumps(scores[room], ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        )
        bootstrap = "\n".join(tags) + "\n" + MODULE + "\n" + loader + "\n"
        body = tail.replace(MODULE, bootstrap, 1)
        (folder / f"{room}.html").write_text(
            head + DATA + data + "</script>" + body, encoding="utf8"
        )
