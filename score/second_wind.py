"""Export the Arrangement tapes as editable events and reusable mono voices."""

import base64
import hashlib
import json
import math
import zlib

import numpy as np

from tools.scores import SCORES

from . import film_arrangement
from .afterglow_voices import HARMONICS
from .export import WEB, publish_bank
from .rice import encode_pcm
from .second_wind_parts import Desk, Tracks
from .second_wind_score import catalog
from .second_wind_voices import SIGNALS, R, sample, signal, synth

# Keep the seeded percussion and the slower multi-oscillator voices in the sample bank.
GENERATED = {
    "pad",
    "pulsing pad",
    "wash",
    "chime",
    "sub",
    "round",
    "electric",
    "pluck",
    "finger",
    "gaze",
}


class Bank:
    """Share a note across attacks and keep separate strikes of the seeded kit."""

    def __init__(self):
        self.voices = {}
        self.percussion = bytearray()
        self.pitched = []

    def add(self, line, noise=False, voice=None, midi=None):
        audio = np.ascontiguousarray(line, dtype="<f4")
        digest = hashlib.sha256(audio).digest()
        existing = self.voices.get(digest)
        if existing is not None:
            return existing[0]
        ident = len(self.voices)
        if voice in GENERATED:
            self.voices[digest] = (ident, len(audio), 0, False, (voice, midi))
            return ident
        # Keep the pitched notes at 16 bits. Use companding for unpitched noise.
        peak = float(abs(audio).max()) or 1.0
        if noise:
            values = np.rint(127 * np.sign(audio) * np.sqrt(abs(audio) / peak)).astype("i1")
        else:
            values = np.rint(audio * (32767 / peak)).astype("<i2")
        self.voices[digest] = (ident, len(audio), peak, noise)
        raw = values.tobytes()
        if noise:
            self.percussion.extend(raw)
        else:
            self.pitched.append((raw, 1))
        return ident


class FilmDesk(Tracks):
    """Bring over the original stereo image and separate the film replies."""

    def emit(self, track, wave, start, gain, pan, voice, midi):
        self.b, offset = divmod(start, self.sec)
        self.b = int(self.b)
        if voice == "kick":
            self.kicks.append(sample(start))
        self.place(
            track,
            0,
            wave,
            float(gain * math.sqrt(1 - pan)),
            float(gain * math.sqrt(1 + pan)),
            midi,
            offset,
            noise=voice is None,
            voice=voice,
        )


def delays(key):
    amount = {
        "velvet-hours": 0.135,
        "static-bloom": 0.31,
        "low-orbit": 0.245,
        "switchback": 0.163,
    }.get(key, 0.21)
    step = 1 / 6 if key in SCORES and SCORES[key].edit_meter == "6/8" else 0.1875
    result = [(step * (a + 1), 0, amount * 0.52**a) for a in range(4)]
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
    release = 0.94 if key == "low-orbit" else 0.12
    tracks[:, -sample(release) :] *= np.linspace(1, 0, sample(release))[:, None]
    arrival = meta["sections"][4 if len(meta["sections"]) > 4 else 1]["bar"]
    gap = {"velvet-hours": 0, "low-orbit": 1 / 8}.get(key, 0 if key in SCORES else 1 / 32)
    if gap:
        end = sample(arrival * desk.sec)
        cut = end - sample(desk.sec * gap)
        fade = sample(0.066)
        tracks[:, cut - fade : cut] *= np.linspace(1, 0, fade)[:, None]
        tracks[:, cut:end] = 0
    for i in range(len(tracks)):
        tracks[i] = 1.3 * np.tanh(tracks[i] / 1.3)
    gain = float(0.91 / max(np.max(abs(tracks.sum(axis=0))), np.max(abs(tracks))))
    tracks *= gain
    return {
        "delays": taps,
        "duck": duck,
        "fade": [release] * len(tracks),
        "gain": gain,
        "gap": gap,
        "arrival": arrival,
    }


def render(meta):
    bank = Bank()
    key = meta["key"]
    if key in SCORES:
        desk = FilmDesk(meta["bar"], meta["bars"], bank, lanes=len(meta["instruments"]))
        film_arrangement.perform(key, desk.emit)
    else:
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
    anchor = meta["chords"][fx["arrival"]]
    signals = {
        kind: signal(kind, meta["bpm"], anchor["root"], anchor["notes"]) for kind in SIGNALS
    }
    return {
        "key": key,
        "rate": R,
        "bar": desk.sec,
        "bars": meta["bars"],
        "sections": meta["sections"],
        "beat": 60 / meta["bpm"],
        "signals": signals,
        "harmonics": HARMONICS,
        "rows": desk.events,
        "leads": desk.leads,
        "kicks": desk.kicks,
        "fx": fx,
        "voices": list(bank.voices.values()),
        "samples": base64.b64encode(zlib.compress(bank.percussion, 4)).decode("ascii"),
        "pitched": base64.b64encode(encode_pcm(bank.pitched)).decode("ascii"),
    }, peaks


def publish(directory):
    """Build one lazy companion per tape, including only the audible choices."""
    tapes = catalog()
    player = b"\n".join(
        (WEB / name).read_bytes() for name in ("rice.js", "tape-tones.js", "tapes-bank.js")
    )
    worker = publish_bank(directory / "tapes-worker.js", player)
    for meta in tapes:
        meta["workerUrl"] = worker
        try:
            bank, meta["waveform"] = render(meta)
        finally:
            synth.cache_clear()
        body = json.dumps(bank, separators=(",", ":")).replace("<", r"\u003c")
        meta["bankUrl"] = publish_bank(
            directory / f"wind-{meta['key']}.js",
            ("document.currentScript.dataset.wind=" + json.dumps(body) + ";\n").encode(),
        )
    return tapes
