"""Check generated release files or recheck one studio ZIP with BetterLeaks."""

import argparse
import base64
import hashlib
import json
import re
import struct
import subprocess
import zlib
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import numpy as np

from . import compact
from .reference.lesson import RATE
from .release_zip import MAX_MEMBER, MAX_PACKAGE, read_archive
from .rice import BLOCK, COPY, MAGIC, RAW

SCANNER = Path(__file__).resolve().parents[1] / "tools/check-release.sh"
BANK = re.compile(r"(?:site/)?sounds/([a-f0-9]{24})\.js")
# Reject oversized expansions before inflation.
MAX_PCM = 64 << 20
MAX_SAMPLES = 4096


def restore_pcm(planes: bytes, channels: int) -> bytes:
    """Integrate legacy differences along time, with one history per channel.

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


def _legacy(data, index, total):
    stream = zlib.decompressobj()
    raw = stream.decompress(data, total + 1)
    if len(raw) != total or not stream.eof or stream.unused_data or stream.unconsumed_tail:
        raise ValueError("Expected one complete sound stream.")
    start = 0
    for _, channels, size in index:
        yield restore_pcm(raw[start : start + size], channels)
        start += size


def _residuals(blocks, k, rows):
    """Decode a bounded group of blocks with the same remainder width."""
    indices, unary, low = zip(*rows, strict=True)
    bits = np.unpackbits(np.frombuffer(b"".join(unary), "u1"), bitorder="little")
    ends = np.flatnonzero(bits).reshape(-1, BLOCK)
    # Within a block each run of zeros ends in a one. Skip the byte padding
    # of the preceding block when counting the first run.
    starts = np.cumsum([0, *map(len, unary[:-1])]) * 8
    quotient = np.diff(ends, axis=1, prepend=starts[:, None] - 1) - 1
    if np.any(quotient > 65535 >> k):
        raise ValueError("Rice residual exceeds a 16-bit word.")
    folded = quotient << k
    if k:
        bits = np.unpackbits(np.frombuffer(b"".join(low), "u1"), bitorder="little")
        folded |= bits.reshape(-1, BLOCK, k) @ (1 << np.arange(k, dtype="<u2"))
    blocks[list(indices)] = (folded >> 1) ^ -(folded & 1)


def _rice_blocks(data, count):
    """Check the stream before expanding the declared number of 256-word blocks."""
    body = memoryview(data)[:-4]
    # A copy occupies five bytes. A literal block is the encoder's upper bound.
    size = len(body) - len(MAGIC)
    checksum = int.from_bytes(data[-4:], "little")
    if not 5 * count <= size <= (1 + 2 * BLOCK) * count or zlib.adler32(body) != checksum:
        raise ValueError("Incomplete or damaged Rice stream.")
    pos = len(MAGIC)

    def take(size):
        nonlocal pos
        pos += size
        if pos > len(body):
            raise ValueError("Truncated Rice block.")
        return body[pos - size : pos]

    blocks = np.empty((count, BLOCK), dtype="<u2")
    orders = [0] * count
    for first in range(0, count, 512):
        groups = defaultdict(list)
        for row in range(first, min(first + 512, count)):
            tag = take(1)[0]
            if tag == RAW:
                blocks[row] = np.frombuffer(take(2 * BLOCK), "<u2")
            elif tag == COPY:
                source = int.from_bytes(take(4), "little")
                if source >= row:
                    raise ValueError("Expected a previously decoded audio block.")
                # Store copies as negative indices until the earlier PCM is ready.
                orders[row] = -1 - source
            else:
                order, k = divmod(tag, 16)
                size = int.from_bytes(take(2), "little")
                if order > 4 or not 32 <= size <= 510:
                    raise ValueError("Invalid Rice block header.")
                unary = take(size)
                runs = int.from_bytes(unary, "little")
                if runs.bit_count() != BLOCK or unary[-1] == 0:
                    raise ValueError("Invalid Rice quotient count or padding.")
                orders[row] = order
                groups[k].append((row, unary, take(32 * k)))
        for k, rows in groups.items():
            _residuals(blocks, k, rows)
    if pos != len(body):
        raise ValueError("Unexpected data after the last Rice block.")
    return blocks, orders


def _lane(blocks, orders, first, count, frames):
    """Integrate each run of one order, carrying history only within this lane.

    A zero second difference continues the previous rise from 5 to 8.

    >>> blocks = np.zeros((2, BLOCK), dtype="<u2")
    >>> blocks[0, -2:] = [5, 8]
    >>> words = _lane(blocks, [0, 2], 0, 2, 2 * BLOCK)
    >>> words[BLOCK - 1 : BLOCK + 2].tolist()
    [8, 11, 14]
    """
    row = first
    for order, run in groupby(orders[first : first + count]):
        end = row + len(list(run))
        if order < 0:
            blocks[row:end] = blocks[-1 - order]
        elif order:
            # The previous sample and its first three backward differences
            # seed successive integrations, starting with the highest order.
            a, b, c, d = map(int, blocks[row - 1, -4:]) if row > first else (0, 0, 0, 0)
            history = (d, d - c, d - 2 * c + b, d - 3 * c + 3 * b - a)
            words = blocks[row:end].reshape(-1)
            for seed in reversed(history[:order]):
                words[0] = (int(words[0]) + seed) & 65535
                np.cumsum(words, dtype="<u2", out=words)
        row = end
    lane = blocks[first : first + count].reshape(-1)
    if lane[frames:].any():
        raise ValueError("Expected zero padding at the end of a lane.")
    return lane[:frames]


def _rice(data, index):
    # The validated PCM limit bounds the decoded words, with at most 255
    # additional words per channel per sample, including very short sounds.
    total = 0
    shapes = []
    for _, channels, size in index:
        frames = size // (2 * channels)
        count = (frames + BLOCK - 1) // BLOCK
        shapes.append((channels, frames, count))
        total += channels * count
    blocks, orders = _rice_blocks(data, total)
    row = 0
    for channels, frames, count in shapes:
        left = _lane(blocks, orders, row, count, frames)
        row += count
        if channels == 1:
            yield left.tobytes()
        else:
            side = _lane(blocks, orders, row, count, frames)
            row += count
            pcm = np.empty((frames, 2), dtype="<u2")
            pcm[:, 0] = left
            np.subtract(left, side, out=pcm[:, 1])
            yield pcm.tobytes()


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
    # A canonical index entry fits 84 bytes including the digest, channel
    # count, decimal PCM length and separators. Parse only the bounded index.
    prefix = b"document.currentScript.dataset.bank = '["
    suffix = b"\"]';\n"
    split = script.find(b']],"', len(prefix), len(prefix) + MAX_SAMPLES * 84 + 4)
    if (
        len(script) > MAX_MEMBER
        or split < 0
        or not script.startswith(prefix)
        or not script.endswith(suffix)
    ):
        raise ValueError("Invalid sound bank envelope.")
    index = json.loads(script[len(prefix) : split + 2])
    if not isinstance(index, list) or not 1 <= len(index) <= MAX_SAMPLES:
        raise ValueError("Invalid sound bank.")
    total = 0
    seen = set()
    for entry in index:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError("Invalid sample entry.")
        key, channels, size = entry
        if (
            not isinstance(key, str)
            or not re.fullmatch("[0-9a-f]{64}", key)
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
    payload = script[split + 4 : -len(suffix)]
    data = base64.b64decode(payload, validate=True)
    if data.startswith(MAGIC):
        sounds = _rice(data, index)
        encode = compact.bundle
    else:
        sounds = _legacy(data, index, total)
        encode = compact.legacy_bundle

    samples = []
    for (key, channels, _), pcm in zip(index, sounds, strict=True):
        _check_wave(pcm, channels)
        if hashlib.sha256(bytes([channels]) + pcm).hexdigest() != key:
            raise ValueError("Sample digest mismatch.")
        samples.append((key, channels, pcm))
    if encode(samples) != script:
        raise ValueError("Unexpected wrapper, index or encoding.")
    # Slice the final JSON field by position. A global replace can eat index text.
    return script[: split + 4] + suffix, payload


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
