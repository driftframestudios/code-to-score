"""Lossless storage for studio PCM. Each bank has its own block dictionary."""

import struct
import zlib
from collections.abc import Iterable

import numpy as np

BLOCK = 256
COPY = 254
RAW = 255
MAGIC = b"R1"


def lanes(pcm: bytes, channels: int):
    """Represent stereo as the left channel and the signed distance to the right.

    >>> pcm = struct.pack("<hhhh", 8, 6, 10, 11)
    >>> [lane.tolist() for lane in lanes(pcm, 2)]
    [[8, 10], [2, -1]]
    >>> [lane.tolist() for lane in lanes(pcm, 1)]
    [[8, 6, 10, 11]]
    """
    if channels not in (1, 2) or not pcm or len(pcm) % (2 * channels):
        raise ValueError("Use complete mono or stereo frames.")
    words = np.frombuffer(pcm, dtype="<i2").reshape(-1, channels)
    yield words[:, 0]
    if channels == 2:
        yield words[:, 0] - words[:, 1]


def _predict(words):
    """Choose a difference order and Rice width per block, retaining lane history."""
    blocks = words.reshape(-1, BLOCK)
    tags = np.full(len(blocks), RAW, dtype="u1")
    sizes = np.full(len(blocks), BLOCK * 2, dtype="i4")
    best = np.zeros_like(blocks, dtype="<u2")
    deltas = words.copy()
    for order in range(5):
        if order:
            deltas[1:] -= deltas[:-1]
        # Fold signed 16-bit errors into 0, 1, 2, 3 ... for 0, -1, 1, -2 ...
        folded = ((deltas << 1) ^ (deltas >> 15)).astype("<u2").reshape(-1, BLOCK)
        k = np.floor(np.log2(np.maximum(1, folded.mean(axis=1)))).astype("u1")
        unary = BLOCK + (folded >> k[:, None]).sum(axis=1, dtype="i4")
        cost = 2 + (unary + 7) // 8 + (BLOCK // 8) * k.astype("i4")
        use = cost < sizes
        sizes[use] = cost[use]
        best[use] = folded[use]
        tags[use] = 16 * order + k[use]
    return tags, best


def _encode_lane(words, seen, first, stream):
    padded = np.pad(words, (0, -len(words) % BLOCK)).astype("<i2", copy=False)
    blocks = padded.reshape(-1, BLOCK)
    tags, residuals = _predict(padded)
    # Pack equal-width remainders together in NumPy. Keep unary runs byte-aligned.
    payloads = {}
    for tag in np.unique(tags):
        if tag == RAW:
            continue
        indices = np.flatnonzero(tags == tag)
        k = int(tag) & 15
        for offset in range(0, len(indices), 1024):
            rows = indices[offset : offset + 1024]
            values = residuals[rows]
            stops = np.cumsum((values >> k) + 1, axis=1, dtype="i4") - 1
            unary = np.zeros((len(rows), int(stops.max()) + 1), dtype="u1")
            np.put_along_axis(unary, stops, 1, axis=1)
            runs = np.packbits(unary, axis=1, bitorder="little")
            bits = (values[:, :, None] >> np.arange(k, dtype="u2")) & 1
            tails = np.packbits(bits.reshape(len(rows), -1), axis=1, bitorder="little")
            for row, run, size, tail in zip(
                rows, runs, stops[:, -1] // 8 + 1, tails, strict=True
            ):
                payloads[row] = (
                    struct.pack("<H", size) + run[:size].tobytes() + tail.tobytes()
                )

    for i, block in enumerate(blocks):
        raw = block.tobytes()
        previous = seen.setdefault(raw, first + i)
        if previous < first + i:
            stream.extend(struct.pack("<BI", COPY, previous))
        else:
            stream.append(tags[i])
            stream.extend(raw if tags[i] == RAW else payloads[i])
    return first + len(blocks)


def encode_pcm(samples: Iterable[tuple[bytes, int]]) -> bytes:
    """Write whole blocks in channel order, then a checksum of the coded stream."""
    stream = bytearray(MAGIC)
    seen = {}
    first = 0
    for pcm, channels in samples:
        for words in lanes(pcm, channels):
            first = _encode_lane(words, seen, first, stream)
    stream.extend(struct.pack("<I", zlib.adler32(stream)))
    return bytes(stream)
