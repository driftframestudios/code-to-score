"""Check generated release files or recheck one studio ZIP with BetterLeaks."""

import argparse
import base64
import hashlib
import json
import re
import struct
import subprocess
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import numpy as np

from .compact import bundle
from .reference.lesson import RATE
from .release_zip import MAX_MEMBER, MAX_PACKAGE, read_archive

SCANNER = Path(__file__).resolve().parents[1] / "tools/check-release.sh"
BANK = re.compile(r"(?:site/)?sounds/([a-f0-9]{24})\.js")
# Reject oversized expansions before inflation.
MAX_PCM = 64 << 20
MAX_SAMPLES = 4096


def restore_pcm(planes: bytes, channels: int) -> bytes:
    """Integrate differences along time, with one history per channel.

    The same four differences describe two stereo frames or four mono frames.

    >>> words = bytes([1, 9, 255, 237, 0, 0, 255, 255])
    >>> list(restore_pcm(words, 2)[::2])
    [1, 9, 2, 8]
    >>> list(restore_pcm(words, 1)[::2])
    [1, 12, 32, 42]
    """
    low, high = np.frombuffer(planes, dtype="u1").reshape(2, -1)
    delta = (low.astype("<u2") + high.astype("<u2") * 256).reshape(-1, channels)
    for _ in range(3):
        np.cumsum(delta, axis=0, dtype="<u2", out=delta)
    return delta.tobytes()


def _check_wave(pcm: bytes, channels: int):
    # The two filmed lessons carry the exact stereo header written by export.wav.
    # Ancillary chunks (including INFO tags) need their own review.
    if not pcm.startswith(b"RIFF"):
        return
    if channels != 2 or len(pcm) <= 44 or len(pcm) % 4:
        raise ValueError("Expected complete stereo WAV frames.")
    header = (
        b"RIFF"
        + struct.pack("<I", len(pcm) - 8)
        + b"WAVEfmt "
        + struct.pack("<IHHIIHH", 16, 1, 2, RATE, RATE * 4, 4, 16)
        + b"data"
        + struct.pack("<I", len(pcm) - 44)
    )
    if pcm[:44] != header:
        raise ValueError("Review the embedded WAV header.")


def _verify_bank(script: bytes) -> tuple[bytes, bytes]:
    """Return the original envelope and only the canonical compressed audio."""
    _, _, body = script.partition(b"'")
    index, text = json.loads(body.partition(b"'")[0])
    if (
        not isinstance(index, list)
        or not 1 <= len(index) <= MAX_SAMPLES
        or not isinstance(text, str)
    ):
        raise ValueError("Invalid sound bank.")
    total = 0
    seen = set()
    for key, channels, size in index:
        if (
            not re.fullmatch("[0-9a-f]{64}", key)
            or key in seen
            or type(channels) is not int
            or channels not in (1, 2)
            or type(size) is not int
            or size <= 0
            or size % (2 * channels)
        ):
            raise ValueError("Invalid sample entry.")
        seen.add(key)
        total += size
    if total > MAX_PCM:
        raise ValueError("Expanded bank exceeds the audio budget.")
    payload = text.encode("ascii")
    stream = zlib.decompressobj()
    data = stream.decompress(base64.b64decode(payload, validate=True), total + 1)
    if len(data) != total or not stream.eof or stream.unused_data or stream.unconsumed_tail:
        raise ValueError("Expected one complete sound stream.")

    samples = []
    start = 0
    for key, channels, size in index:
        pcm = restore_pcm(data[start : start + size], channels)
        _check_wave(pcm, channels)
        if hashlib.sha256(bytes([channels]) + pcm).hexdigest() != key:
            raise ValueError("Sample digest mismatch.")
        samples.append((key, channels, pcm))
        start += size
    if bundle(samples) != script:
        raise ValueError("Unexpected wrapper, index or encoding.")
    # Slice the final JSON field by position. A global replace can eat index text.
    end = script.rindex(b'"')
    return script[: end - len(payload)] + script[end:], payload


def _members(path: Path):
    """Read one delivery tree or ZIP. Use logical names only, never extract paths."""
    if path.is_symlink():
        raise ValueError("Use regular release files.")
    if not path.is_dir():
        yield from read_archive(path)
        return
    total = 0
    for item in sorted(path.rglob("*")):
        if item.is_symlink():
            raise ValueError("Use regular release files.")
        if item.is_dir() or (item.parent == path and item.suffix == ".zip"):
            continue
        size = item.stat().st_size
        total += size
        if not item.is_file() or size > MAX_MEMBER or total > MAX_PACKAGE:
            raise ValueError("Check the release tree and size limits.")
        yield item.relative_to(path).as_posix(), item.read_bytes()


def _stage(package: Path, folder: Path, audio: Path, verified: dict[str, bytes]):
    """Keep the file intact unless every byte of its bank can be accounted for."""
    names = []
    found = set()
    invalid = False
    for name, data in _members(package):
        if any(
            part in ("", ".", "..") or not re.fullmatch(r"[\w.-]+", part)
            for part in name.split("/")
        ):
            raise ValueError("Check release member names.")
        names.append(name)
        if match := BANK.fullmatch(name):
            digest = hashlib.sha256(data).hexdigest()
            found.add(digest)
            try:
                if not digest.startswith(match[1]):
                    raise ValueError("Bank address mismatch.")
                if digest not in verified:
                    envelope, payload = _verify_bank(data)
                    key = hashlib.sha256(payload).hexdigest()
                    (audio / (key + ".b64")).write_bytes(payload)
                    verified[digest] = envelope
                data = verified[digest]
            except (ValueError, TypeError, RecursionError, zlib.error):
                # Scan the original, then refuse it even if no credential rule fires.
                invalid = True
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    if package.is_file():
        names.append(package.name)
    (folder.parent / f"{folder.name}-paths.txt").write_text(
        "\n".join(names), encoding="utf8"
    )
    return set() if invalid else found


def _audit(path: Path, expected: set[str] | None):
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "scan"
        audio = root / "verified-pcm"
        audio.mkdir(parents=True)
        verified = {}
        invalid = False
        packages = [path, *sorted(path.glob("*.zip"))] if path.is_dir() else [path]
        for i, package in enumerate(packages):
            folder = root / "package" / str(i)
            folder.mkdir(parents=True)
            found = _stage(package, folder, audio, verified)
            if expected is None:
                expected = found
            if not found or found != expected:
                invalid = True
        outcome = subprocess.run(
            ["bash", str(SCANNER)], cwd=tmp, capture_output=True, check=False
        )
        if outcome.returncode == 42:
            raise ValueError("BetterLeaks flagged release content. Review it privately.")
        if outcome.returncode:
            raise ValueError("Release scan failed. Check the pinned scanner and its probe.")
        if invalid:
            raise ValueError("Release audio verification failed. Rebuild the shared banks.")
        print(f"BetterLeaks passed. Verified {len(verified)} distinct shared sound banks.")


def audit_release(path: Path, *, expected: set[str] | None = None):
    """Scan a private copy. Keep paths and scanner diagnostics out of release logs."""
    try:
        _audit(path, expected)
    except (OSError, EOFError, BadZipFile, RuntimeError, UnicodeError, zlib.error):
        raise ValueError(
            "Check the original release files and scanner prerequisites."
        ) from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    try:
        audit_release(parser.parse_args().package)
    except ValueError as error:
        parser.exit(1, str(error) + "\n")
