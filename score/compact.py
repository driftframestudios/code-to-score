"""Share identical sounds across the rooms that use them in a portable build."""

import base64
import hashlib
import json
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

from .export import WEB, sample_reader
from .rice import encode_pcm
from .routes import asset_url

DATA = '<script type="application/json" id="data">'
MODULE = '<script type="module">'


def planes(pcm: bytes, channels: int) -> bytes:
    """Pack third differences per channel, low bytes first.

    A rising sequence 1, 3, 6, 10 has constant second differences. One
    more pass turns that run into zeros that DEFLATE can store cheaply.
    The legacy verifier integrates three times to restore the exact 16-bit words.

    >>> samples = bytes([1, 0, 3, 0, 6, 0, 10, 0])
    >>> list(planes(samples, 1))
    [1, 0, 0, 0, 0, 0, 0, 0]
    """
    if channels not in (1, 2) or len(pcm) % (2 * channels):
        raise ValueError("Use complete mono or stereo frames.")
    delta = np.frombuffer(pcm, dtype="<u2").copy()
    for _ in range(3):
        delta[channels:] -= delta[:-channels]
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
        if room == "listening":
            for key, clip in score["performances"].items():
                score["performances"][key] = reference(clip, 2)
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
    """One lossless stream per set of readers. Keep the score index inspectable."""
    notes = list(samples)
    index = [[key, channels, len(raw)] for key, channels, raw in notes]
    stream = encode_pcm((raw, channels) for _, channels, raw in notes)
    return _script(index, stream)


def _script(index, stream: bytes):
    payload = base64.b64encode(stream).decode("ascii")
    data = json.dumps([index, payload], separators=(",", ":"))
    return f"document.currentScript.dataset.bank = '{data}';\n".encode()


def legacy_bundle(samples):
    """Reproduce the earlier DEFLATE format for pre-v1 audits and old static tabs."""
    index = []
    body = bytearray()
    for key, channels, raw in samples:
        index.append([key, channels, len(raw)])
        body.extend(planes(raw, channels))
    return _script(index, zlib.compress(body, level=6))


def address_companions(folder: Path, desk: dict, patchbay: dict, *, prepare_worker=None):
    """Move each published script once. Bind only the manifest fields that own it."""
    paths = {}
    for script in folder.glob("*.js"):
        query = asset_url(script.name, script.read_bytes())
        # Resolve the score's original reference, then address the bytes we ship.
        published = query
        if prepare_worker and script.name == "tapes-worker.js":
            prepare_worker(script)
            published = asset_url(script.name, script.read_bytes())
        target = folder / "sounds" / published.split("?v=")[1] / script.name
        target.parent.mkdir(parents=True, exist_ok=True)
        script.rename(target)
        paths[query] = target.relative_to(folder).as_posix()

    for tape in desk["tapes"]:
        tape["bankUrl"] = paths[tape["bankUrl"]]
        tape["workerUrl"] = paths[tape["workerUrl"]]
    for family in desk["voiceBanks"].values():
        family["url"] = paths[family["url"]]
    patchbay["cloudUrl"] = paths[patchbay["cloudUrl"]]


def compact(folder: Path, *, prepare_worker=None) -> set[str]:
    """Write the shared banks and return their full digests for release verification."""
    digests = set()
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
    address_companions(
        folder, scores["freeplay"], scores["patchbay"], prepare_worker=prepare_worker
    )
    for rooms, samples in group(scores).items():
        content = bundle(samples)
        digest = hashlib.sha256(content).hexdigest()
        digests.add(digest)
        name = digest[:24] + ".js"
        (banks / name).write_bytes(content)
        for room in rooms:
            scripts[room].append(f'<script data-bank src="sounds/{name}"></script>')

    reader = sample_reader()
    loader = reader + (WEB / "unpack.js").read_text(encoding="utf8")
    for room in scripts.keys() | {"freeplay", "patchbay"}:
        tags = scripts.get(room, [])
        head, tail = pages[room]
        head = head.replace('data-banks="0"', f'data-banks="{len(tags)}"', 1)
        data = json.dumps(scores[room], ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        )
        body = tail
        if tags:
            before, _, script = tail.partition(MODULE)
            player, closing, after = script.partition("</script>")
            if not closing:
                raise ValueError(f"Check the player module in {room}.html.")
            # Keep both the instrument and its ready event behind the same check.
            player = player.removeprefix(reader)
            bootstrap = "\n".join([*tags, MODULE, loader, "if (await unpackScore()) {", player, "}"])
            body = before + bootstrap + closing + after
        (folder / f"{room}.html").write_text(
            head + DATA + data + "</script>" + body, encoding="utf8"
        )
    return digests
