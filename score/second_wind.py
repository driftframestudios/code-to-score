"""Export the five Second Wind tapes as editable events and reusable mono voices."""

import base64
import hashlib
import json
import zlib

import numpy as np

from .export import publish as write
from .second_wind_parts import Desk
from .second_wind_score import catalog
from .second_wind_voices import SIGNALS, R, sample, signal, synth


class Bank:
    """Share a note across attacks and keep separate strikes of the seeded kit."""

    def __init__(self):
        self.voices = {}
        self.samples = bytearray()

    def add(self, line, noise=False):
        audio = np.ascontiguousarray(line, dtype="<f4")
        digest = hashlib.sha256(audio).digest()
        voice = self.voices.get(digest)
        if voice is not None:
            return voice[0]
        # Keep the pitched notes at 16 bits. Use companding for unpitched noise.
        peak = float(abs(audio).max()) or 1.0
        if noise:
            values = np.rint(127 * np.sign(audio) * np.sqrt(abs(audio) / peak)).astype("i1")
        else:
            values = np.rint(audio * (32767 / peak)).astype("<i2")
            # Split the byte planes of third differences for sustained notes.
            for _ in range(3):
                values[1:] -= values[:-1]
            values = values.view("u1").reshape(-1, 2).T
        ident = len(self.voices)
        self.voices[digest] = (ident, len(audio), peak, noise)
        self.samples.extend(values.tobytes())
        return ident

    def encode(self):
        return base64.b64encode(zlib.compress(self.samples, 4)).decode("ascii")


def delays(key):
    amount = {
        "velvet-hours": 0.135,
        "static-bloom": 0.31,
        "low-orbit": 0.245,
        "switchback": 0.163,
    }[key]
    result = [
        (div, 0, amount * 0.52**a) for a, div in enumerate((0.1875, 0.375, 0.5625, 0.75))
    ]
    room = (19, 38, 56, 81, 96, 127, 160, 197, 233, 291, 324, 397)
    size = 0.058 if key == "static-bloom" else 0.03
    result.extend(
        (0, ms / 1000, size * (1 - j * 0.039) * (-1) ** (j // 2))
        for j, ms in enumerate(room)
    )
    return result


def finish(desk, meta):
    key = meta["key"]
    if key == "lead-sounds":
        return {
            "delays": [],
            "duck": 0,
            "fade": [0.031, 0.034, 0.034, 0.034],
            "gain": 1,
            "gap": 0,
            "arrival": 4,
        }
    tracks = desk.stems
    taps = delays(key)
    for i in (0, 1):
        pair = tracks[i]
        for div, seconds, amount in taps:
            n = sample(div * desk.sec + seconds)
            pair[n:] += pair[:-n, ::-1] * (amount * (0.7 if i and div else 1))
    duck = 0.53 if key == "switchback" else 0.34
    env = np.ones(desk.length, np.float32)
    for frame in desk.kicks:
        tail = env[frame : frame + sample(0.22)]
        t = np.arange(len(tail)) / R
        tail *= 1 - duck * (1 - np.exp(-t * 720)) * np.exp(-14 * t)
    tracks[1] *= env[:, None]
    tracks[2] *= 0.48 + 0.52 * env[:, None]
    tracks[:, -sample(0.94) :] *= np.linspace(1, 0, sample(0.94))[:, None]
    arrival = meta["sections"][4]["bar"]
    gap = {"velvet-hours": 0, "low-orbit": 1 / 8}.get(key, 1 / 32)
    if gap:
        end = sample(arrival * desk.sec)
        cut = end - sample(desk.sec * gap)
        fade = sample(0.066)
        tracks[:, cut - fade : cut] *= np.linspace(1, 0, fade)[:, None]
        tracks[:, cut:end] = 0
    for i in range(4):
        tracks[i] = 1.3 * np.tanh(tracks[i] / 1.3)
    gain = float(0.91 / max(np.max(abs(tracks.sum(axis=0))), np.max(abs(tracks))))
    tracks *= gain
    return {
        "delays": taps,
        "duck": duck,
        "fade": [0.94] * 4,
        "gain": gain,
        "gap": gap,
        "arrival": arrival,
    }


def render(meta):
    bank = Bank()
    key = meta["key"]
    desk = Desk(key, bank)
    desk.arrange(key)
    fx = finish(desk, meta)
    # Use actual bus levels for the overview, including silence before a return.
    edges = np.rint(np.arange(meta["bars"] * 4) * desk.sec * R / 4).astype(int)
    peaks = [
        np.maximum.reduceat(np.maximum(abs(track[:, 0]), abs(track[:, 1])), edges)
        .astype(float)
        .round(3)
        .tolist()
        for track in desk.stems
    ]
    signals = {kind: signal(kind, key, bank) for kind in SIGNALS}
    return {
        "key": key,
        "rate": R,
        "bar": desk.sec,
        "bars": meta["bars"],
        "sections": meta["sections"],
        "beat": 60 / meta["bpm"],
        "signals": signals,
        "rows": desk.events,
        "leads": desk.leads,
        "kicks": desk.kicks,
        "fx": fx,
        "voices": list(bank.voices.values()),
        "samples": bank.encode(),
    }, peaks


def publish(directory):
    """Build one lazy companion per tape, including only the audible choices."""
    tapes = catalog()
    for meta in tapes:
        try:
            bank, meta["waveform"] = render(meta)
        finally:
            synth.cache_clear()
        body = json.dumps(bank, separators=(",", ":")).replace("<", r"\u003c")
        write(
            directory / f"wind-{meta['key']}.js",
            ("document.currentScript.dataset.wind=" + json.dumps(body) + ";\n").encode(),
        )
    return tapes
