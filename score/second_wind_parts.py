"""Write each band's notes, kit and entrances in performance order."""

import math

import numpy as np

from . import afterglow_voices as ag
from . import band, soundscapes
from .afterglow_cues import ARPEGGIO
from .second_wind_score import LEADS, SONGS, H, progression
from .second_wind_voices import sample, synth

THEME = (66, 70, 73, 70, 77)


def high_dance(k, j):
    return k in (4, 6) or k == 2 and j >= 4


class Desk:
    def __init__(self, key, bank):
        self.song = SONGS[key]
        self.sec = self.song.bar
        self.length = sample(self.sec * self.song.length)
        self.stems = np.zeros((4, self.length, 2), np.float32)
        self.soft = ag.kit(False)
        self.hard = ag.kit(True)
        self.sounds = band.kit()
        self.rng = np.random.default_rng(
            {
                "velvet-hours": 600,
                "static-bloom": 601,
                "low-orbit": 602,
                "switchback": 603,
                "lead-sounds": 604,
            }[key]
        )
        self.kicks = []
        self.bank = bank
        self.events = [[] for _ in range(4)]
        self.leads = {}
        self.b = 0

    def add(self, i, u, x, gain, pan=0, delay=0, *, midi=None, noise=False, voice=None):
        a = (1 + pan) * math.pi * 0.25
        self.place(
            i, u, x, gain * math.cos(a), gain * math.sin(a), midi, delay, noise, voice
        )

    def place(self, i, u, x, left, right, midi=None, delay=0, noise=False, voice=None):
        n = sample(self.sec * (self.b + u) + delay)
        if n < 0 or n >= self.length:
            return
        y = x[: self.length - n]
        self.stems[i, n : n + len(y), 0] += left * y
        self.stems[i, n : n + len(y), 1] += right * y
        self.events[i].append(
            [n, self.bank.add(x, noise, voice, midi), left, right, midi, self.b]
        )

    def play(self, i, u, v, p, d, g, pan=0, late=0):
        self.add(i, u, synth(v, p, round(d, 3)), g, pan, late, midi=p, voice=v)

    def arrange(self, key):
        if key == "lead-sounds":
            self.compare()
            return
        write = {
            "velvet-hours": self.velvet,
            "static-bloom": self.bloom,
            "low-orbit": self.orbit,
            "switchback": self.switch,
        }[key]
        for k, (_, n, symbols, _) in enumerate(self.song.parts):
            for j, name in enumerate(progression(symbols, n)):
                write(k, j, n, *H[name])
                self.b += 1

    def compare(self):
        # Match the reference over all eight bars. Keep three independent backing parts.
        for v in reversed(LEADS):
            self.stems[0].fill(0)
            self.events[0] = []
            for i in range(8):
                self.b = i
                riff = (
                    [(0, 60), (2, 67), (3, 63), (6, 70), (8, 72), (11, 67), (14, 63)]
                    if i % 2 == 0
                    else [(0, 60), (3, 63), (5, 67), (7, 74), (10, 72), (13, 70), (14, 67)]
                )
                for slot, p in riff:
                    x = soundscapes.voice("acid", p) if v == "acid" else synth(v, p, 0.49)
                    gain = (
                        (0.183 if slot % 4 == 0 else 0.137)
                        * 0.27
                        / np.sqrt(np.mean(x[:12000] ** 2))
                    )
                    self.place(0, slot / 16, x, gain, gain, p)
            self.fade(0, 0.031)
            level = float(0.084 / np.sqrt(np.mean(self.stems[0] ** 2)))
            self.stems[0] *= level
            for row in self.events[0]:
                row[2] *= level
                row[3] *= level
            self.leads[v] = self.events[0]

        for i in range(8):
            self.b = i
            for s in [0, 4, 8, 12] if i % 4 < 2 else [0, 5, 10, 14]:
                self.place(3, s / 16, self.hard("kick"), 0.29, 0.29)
            for s in [4, 12] if i % 4 < 2 else [8]:
                self.place(3, s / 16, self.hard("clap"), 0.165, 0.165)
            for s in range(0, 16, 2):
                pan = 0.21 * (-1) ** (s // 2)
                self.place(
                    3,
                    s / 16,
                    self.hard("open hat" if s % 4 else "closed hat"),
                    0.026 * (1 - pan),
                    0.026 * (1 + pan),
                    noise=True,
                )
            for p in (48, 55, 58, 63, 67):
                pan = (-1) ** p * 0.38
                self.place(
                    1,
                    0,
                    synth("wash", p, 1.9),
                    0.017 * (1 - pan),
                    0.017 * (1 + pan),
                    p,
                    voice="wash",
                )
            for s in (2, 6, 10, 14):
                self.place(
                    2, s / 16, synth("sub", 36, 0.212), 0.136, 0.136, 36, voice="sub"
                )
        for track in range(1, 4):
            self.fade(track, 0.034)

    def fade(self, track, seconds):
        self.stems[track, -sample(seconds) :] *= np.linspace(1, 0, sample(seconds))[:, None]

    def beat(self, at, what, level, pan=0, lag=0):
        hit = (
            self.hard(what[1:])
            if what.startswith("*")
            else self.soft(what)
            if what in ("kick", "rim", "closed hat", "open hat")
            else self.sounds[what]
        )
        self.add(3, at, hit, level, pan, lag, noise=what.endswith("hat"))
        if what.endswith("kick"):
            self.kicks.append(sample((self.b + at) * self.sec + lag))

    def chord(self, ns, volume, d=1.1, v="pad", u=0):
        for i, p in enumerate(ns):
            self.play(
                1,
                u,
                v,
                p,
                d * self.sec,
                volume,
                (-1) ** i * (0.25 + 0.115 * i),
                i * 0.007,
            )

    def rise(self, t, volume):
        # Two short, reversed cymbal tails and a rising, narrow noise band.
        x = self.rng.standard_normal(sample(self.sec * t))
        phase = np.linspace(0, 1, len(x))
        x = (x - np.roll(x, 1)) * phase**3
        self.add(3, 1 - t, x * 0.21, volume, -0.4, noise=True)
        for i in (0, 1):
            self.add(
                3,
                0.99,
                self.sounds["brush"][::-1],
                volume * 0.7,
                (-1) ** i * 0.74,
                -0.14 + 0.02 * i,
            )

    def velvet(self, k, j, n, root, ch):
        tag = k == 7
        final = tag and j >= 2
        full = k in (2, 4, 6)
        h = self.sec / 6
        if not final:
            self.chord(ch[:4], 0.048 if full else 0.026)
        for part, gain in [(0, 0.072), (3, 0.055), (5, 0.047)]:
            if (k == 0 and j == 0 and part) or (tag and part > 0) or (k == 5 and part == 3):
                continue
            for idx, p in enumerate(ch[1:4]):
                self.play(
                    1,
                    part / 6,
                    "electric",
                    p,
                    1.18 if part == 0 else 0.65,
                    gain,
                    0.26 + 0.11 * idx,
                    idx * 0.012 + 0.012,
                )
            self.play(
                1,
                part / 6,
                "finger",
                ch[(part + j) % 4],
                0.82,
                0.15 if full else 0.09,
                -0.53,
                0.038,
            )
        if not final and (k > 0 or j == 3) and not (k == 5 and j < 2):
            for s, r, d, g in [
                (0, 0, 2.15, 0.39),
                (2, 7, 0.74, 0.24),
                (3, 12, 1.28, 0.23),
                (4.5, 7, 0.52, 0.2),
                (5.25, 0, 0.58, 0.23),
            ]:
                if not full and s in (2, 4.5):
                    continue
                if k == 3 and j == 3 and s > 0:
                    continue
                self.play(2, s / 6, "round", root + r, d * h, g, 0, 0.005)
            if k == 3 and j == 3:
                for i, p in enumerate((37, 39, 41)):
                    self.play(2, (3 + i) / 6, "round", p, 0.23, 0.33)
        if not final and (
            full
            or k == 1
            or (k == 5 and j > 1)
            or (k == 0 and j >= 2)
            or (k == 3 and j < 2)
        ):
            for s in [0, 2.5, 4] if full else [0, 4.5]:
                self.beat(s / 6, "kick", 0.58 if s == 0 else 0.34)
            self.beat(3 / 6, "rim", 0.33, 0.04, 0.013)
            if full:
                self.beat(0.5, "snare", 0.2, -0.17, 0.021)
            if j % 2:
                self.beat(5.5 / 6, "rim", 0.12, -0.35)
        if k in (1, 2, 4, 6) or (k == 5 and j >= 2) or (k == 3 and j < 3):
            for a in range(6):
                self.beat(
                    a / 6,
                    "brush" if a % 3 == 0 else "closed hat",
                    0.062 if a % 3 == 0 else 0.032,
                    -0.36,
                    0.008 if a % 3 else 0,
                )
                if full and a % 3 == 1:
                    self.beat((a + 0.52) / 6, "hat", 0.026, 0.43)
            if full and j % 4 == 3:
                for idx, s in enumerate((4, 4.71, 5, 5.5)):
                    self.beat(s / 6, "rim", 0.09 + idx * 0.039, -0.45 + idx * 0.3)
        elif k == 3 and j == 3:
            self.rise(0.5, 0.16)
        if tag:
            if j == 0:
                line = [(0, 73), (1.5, 70), (3, 68)]
            elif j == 1:
                line = [(0, 65), (2, 68), (3.5, 73)]
            elif j == 2:
                line = [(0, 70), (1, 68), (2, 66)]
            else:
                line = []
        elif k == 3:
            line = [(0, ch[3]), (2.5, ch[2]), (4, ch[1])]
        elif k == 5:
            line = (
                [(0.5, ch[2] - 12), (3, ch[1]), (4.5, ch[2])]
                if j % 2 == 0
                else [(1, ch[3]), (3.5, ch[4])]
            )
        elif k == 1:
            line = (
                [(0.5, ch[1]), (1.5, ch[2]), (3.5, ch[3]), (5, ch[2])]
                if j % 2 == 0
                else [(0, ch[2]), (2.5, ch[1]), (3.5, ch[2])]
            )
        elif j % 4 == 0:
            line = list(zip((0, 1, 2, 3.5, 4.5), THEME))
        elif j % 4 == 1:
            line = [(0, 78), (2, 73), (3, 70), (4.5, 68)]
        elif j % 4 == 2:
            line = [(0, ch[2]), (1.5, ch[3]), (3, ch[4]), (5, ch[3])]
        else:
            line = [(0, 75), (1, 73), (2, 70), (4, 68), (5, 65)]
        for a, (s, p) in enumerate(line):
            self.play(
                0,
                s / 6,
                "electric",
                p,
                0.99,
                0.28 if a == 0 else 0.232,
                -0.14,
                0.009 * (a % 2),
            )
            if full and a < 3:
                self.play(
                    0,
                    s / 6,
                    "finger",
                    p + 12 * (k == 6 and j % 2),
                    0.85,
                    0.19,
                    0.38,
                    0.022,
                )
            if k in (4, 6) and a in (1, 3):
                self.play(0, s / 6, "pluck", p + 12, 0.49, 0.07, 0.38, 0.035)
        if full and j % 2:
            for i in range(2):
                self.play(
                    0, (4.5 + i * 0.75) / 6, "finger", ch[3 - i] + 12, 0.6, 0.18, 0.47
                )
        if tag and j == 2:
            self.play(2, 0, "round", 42, 1.9, 0.37)

    def bloom(self, k, j, n, root, ch):
        early = k == 0
        quiet = k in (3, 5) or early or k == 7
        full = k in (2, 4, 6)
        high = k in (4, 6)
        final = k == 7 and j >= 2
        if not (k == 7 and j == 3):
            self.chord(ch[:4], 0.067 if full else 0.039, 1.18, "wash")
        if not final:
            for a in [0, 3, 6, 10, 12, 14] if full else [0, 6, 11] if not quiet else [0]:
                for idx, p in enumerate(ch[:4]):
                    self.play(
                        1,
                        a / 16,
                        "gaze",
                        p,
                        0.86,
                        0.098 if full else 0.06,
                        (-1) ** (idx + j) * 0.75,
                        0.009 * idx,
                    )
                    if full:
                        self.play(
                            1,
                            a / 16,
                            "open",
                            p + 12 * (idx < 2),
                            0.72,
                            0.064,
                            (-1) ** (idx + j + 1) * 0.56,
                            0.034 + 0.004 * idx,
                        )
        if k == 3:
            for p in ch[1:4]:
                self.add(
                    1,
                    0,
                    synth("gaze", p, round(self.sec, 3))[::-1],
                    0.11 + 0.046 * j,
                    self.rng.uniform(-0.7, 0.7),
                    midi=p,
                )
            if j == 3:
                self.rise(0.9, 0.18)
        if full or k == 1 or (k == 3 and j < 2):
            for s in [0, 3, 6, 9, 11, 14] if high else [0, 6, 8, 14]:
                self.play(
                    2,
                    s / 16,
                    "saw" if high else "bass",
                    root + (12 if s == 11 else 7 if s == 14 else 0),
                    0.39 if high else 0.66,
                    0.30 if high else 0.40,
                )
            for s in (
                [0, 3, 7, 10, 14]
                if high and j % 2
                else [0, 3, 6, 10]
                if high
                else [0, 6, 8]
            ):
                self.beat(s / 16, "*kick", 0.80 if not s else 0.55)
            for s in [4, 12]:
                self.beat(s / 16, "snare", 0.48, 0.06, 0.007)
                if full:
                    self.beat(s / 16, "*clap", 0.33, -0.15, 0.017)
            for a in range(0, 16, 1 if high else 2):
                self.beat(
                    a / 16,
                    "open hat" if a in (6, 14) else "closed hat",
                    0.075 if a % 2 == 0 else 0.027,
                    0.38 if a % 4 else -0.44,
                    0.005 * (a % 2),
                )
            if full and j % 4 == 3:
                for a in (9.5, 10.5, 13, 14, 15):
                    self.beat(a / 16, "snare", 0.18 + (a - 9) * 0.032, 0.32)
        if k == 5 and j > 1:
            self.play(2, 0, "round", root, 1.9, 0.34)
        if high or k == 2:
            for a, p in enumerate([ch[i] for i in (0, 2, 1, 3, 2, 1, 4, 2)]):
                self.play(1, a / 8, "finger", p + 12, 0.7, 0.137, (-1) ** a * 0.46, 0.018)
        if early or full:
            melody = [
                list(zip([0, 2, 5, 7, 10], THEME)),
                [(1, 78), (6, 73), (10, 70), (14, 68)],
                [(0, 66), (2, 70), (4, 73), (7, 75), (12, 78)],
                [(2, 80), (5, 78), (8, 75), (10, 73), (13, 68)],
            ][j % 4]
        elif k in (1, 5):
            melody = (
                [(2, ch[1] + 12), (5, ch[3]), (9, ch[2] + 12), (14, ch[4])]
                if j % 2 == 0
                else [(3, ch[3]), (8, ch[4])]
            )
        elif k == 3:
            melody = [(0, ch[2] + 12), (6, ch[1] + 12)] if j < 3 else []
        else:
            melody = (
                [(0, 73), (5, 70), (12, 66)]
                if j == 0
                else [(7, 68)]
                if j == 1
                else [(0, 66)]
                if j == 2
                else []
            )
        for idx, (s, p) in enumerate(melody):
            self.play(
                0,
                s / 16,
                "finger" if early or k == 5 else "gaze",
                p,
                1.34,
                0.35 if full else 0.31,
                -0.15,
            )
            self.play(0, s / 16, "pluck", p, 0.93, 0.16 if full else 0.085, 0.24, 0.026)
            if k == 6:
                self.play(0, s / 16, "gaze", p + 12, 0.7, 0.119, 0.46, 0.041)
        if k in (4, 6) and j % 2 == 1:
            for a, p in enumerate((ch[4], ch[2] + 12, ch[1] + 12)):
                self.play(0, (9 + 2 * a) / 16, "chime", p, 0.64, 0.14, 0.40)
        if final and j == 2:
            self.chord(ch, 0.08, 1.66)
            self.play(2, 0, "round", 42, 2.3, 0.41)

    def orbit(self, k, j, n, root, ch):
        drop = k == 4
        full = k in (2, 4, 6)
        if not (k == 7 and j == 3):
            self.chord(ch[:4], 0.067 if k == 5 else 0.05, 1.31, "wash")
            if full:
                for a, p in enumerate(ch[1:]):
                    self.play(1, 0.5, "electric", p, 0.6, 0.064, 0.26, a * 0.014)
        if k == 3:
            for i in range(4 + 4 * j):
                self.beat(
                    i / (4 + 4 * j), "*closed hat", 0.026 + i * 0.0035, -0.7 + i * 0.09
                )
            for a in range((2, 4, 8, 16)[j]):
                self.beat(0.5 + a / (4, 8, 16, 32)[j], "rim", 0.121 + a * 0.011, 0.23)
            if j == 3:
                self.rise(0.96, 0.24)
        if k in (1, 2, 4, 6) or (k == 5 and j >= 6):
            pulses = [
                [0, 5.5, 10],
                [0, 3, 7, 12.5],
                [0, 6, 11, 14],
                [0, 5, 7.5, 10.5, 14.5],
            ][j % 4]
            if not full:
                pulses = [0, 6, 12.5] if j % 2 else [0, 10.5]
            for a, s in enumerate(pulses):
                self.beat(s / 16, "*kick", 0.91 if a == 0 else 0.71)
                if a == 0 or s >= 10:
                    stop = next((b for b in pulses if b >= 10 and b > s), 16)
                    pitch = root + (7 if s >= 10 and j % 2 else 0)
                    self.play(
                        2,
                        s / 16,
                        "sub",
                        pitch,
                        (stop - s) * self.sec / 16,
                        0.47 if full else 0.35,
                        0,
                        0.018,
                    )
            self.beat(0.5, "snare", 0.43, 0.06, 0.012)
            self.beat(0.5, "*clap", 0.45, -0.26, 0.027)
            if j % 2:
                self.beat(15 / 16, "rim", 0.16, 0.43)
            for a in range(0, 16, 1 if j % 4 == 3 and full else 2):
                self.beat(
                    a / 16,
                    "*open hat" if full and a in (6, 14) else "*closed hat",
                    0.051 if a % 2 == 0 else 0.024,
                    0.3 if a % 4 else -0.41,
                )
            if full:
                for a in [3, 12] if j % 2 == 0 else [5, 14]:
                    for r in range(4):
                        self.beat(
                            (a + r * 0.333) / 16,
                            "closed hat",
                            0.019 + 0.012 * r,
                            (-1) ** a * (0.6 - 0.25 * r),
                        )
            if drop and j % 2 == 1:
                for a in range(3):
                    self.beat((10 + 1.5 * a) / 16, "*clap", 0.21 / (a + 1), (-1) ** a * 0.5)
        if k == 7 and j == 2:
            self.play(2, 0, "sub", 39, 1.54, 0.30)
        if k in (0, 2, 4, 6):
            melody = [
                list(zip((0, 3, 6, 9, 12), THEME)),
                [(0, 78), (4, 75), (11, 73)],
                [(1, 70), (3, 66), (6, 63), (10, 66), (13, 70)],
                [(2, 68), (7, 65), (12, 63)],
            ][j % 4]
        elif k == 3:
            melody = [(1, ch[1] + 12), (7, ch[2] + 12)] if j < 3 else []
        elif k == 7:
            melody = (
                [(0, 73), (7, 70)]
                if j == 0
                else [(2, 68)]
                if j == 1
                else [(0, 63)]
                if j == 2
                else []
            )
        else:
            melody = (
                [(2, ch[1] + 12), (6, ch[3]), (12, ch[1] + 12)]
                if j % 2 == 0
                else [(4, ch[2]), (12, ch[1])]
            )
        for i, (s, p) in enumerate(melody):
            self.play(
                0,
                s / 16,
                "chime" if k != 5 else "electric",
                p,
                1.32,
                0.237 if i == 0 else 0.20,
                -0.21,
            )
            if drop or k == 6:
                self.play(0, s / 16, "pluck", p - 12, 0.52, 0.19, 0.26, 0.016)
            if k == 2 or k == 6:
                self.play(0, (s + 2) / 16, "chime", p + 12, 0.55, 0.066, 0.44, 0.018)
        if k == 6 and j < 10:
            for a in (1, 4, 7, 11, 13, 15):
                self.play(
                    0,
                    a / 16,
                    "pluck",
                    ch[(a + j) % 4] + 12,
                    0.32,
                    0.076,
                    (-1) ** a * 0.35,
                    0.01,
                )
        if k == 5 and j in (3, 7):
            self.rise(0.47, 0.10)
        if k == 5 and j % 2 == 0:
            for a, p in enumerate(ch[2:]):
                self.add(
                    1, 0.25, synth("open", p, 1.08)[::-1], 0.14, -0.56 + 0.49 * a, midi=p
                )

    def switch(self, k, j, n, root, ch):
        fast = k in (2, 4, 6)
        airy = (k == 0 and j == 0) or k == 5 and j < 5 or k == 7 and j > 1
        last = k == 7 and j == 3
        if not last:
            self.chord(
                ch[:4], 0.048 if fast else 0.033, 1.12, "pulsing pad" if fast else "pad"
            )
            if fast:
                for a in (2, 6, 10, 14):
                    for i, p in enumerate(ch[1:4]):
                        self.play(
                            1,
                            a / 16,
                            "muted",
                            p,
                            0.26,
                            0.098,
                            (-1) ** i * 0.53,
                            i * 0.012,
                        )
        if not airy and k != 3:
            for s in (
                [0, 4, 8, 12]
                if high_dance(k, j)
                else [0, 3, 6, 10, 13]
                if j % 2
                else [0, 6, 10, 14]
            ):
                self.beat(s / 16, "*kick", 0.82 if fast else 0.66)
            for a in (4, 12):
                self.beat(a / 16, "*clap", 0.46, -0.13, 0.016)
                self.beat(a / 16, "snare", 0.32, 0.23, 0.006)
            for a in range(0, 16, 1 if fast else 2):
                self.beat(
                    a / 16,
                    "*open hat" if a % 4 == 2 else "*closed hat",
                    0.065 if a % 4 == 2 else 0.025 if a % 2 == 1 else 0.042,
                    (-1) ** (a // 2) * 0.43,
                    (a % 2) * 0.009,
                )
            if j % 4 == 3:
                for a in (11, 13.5, 15):
                    self.beat(a / 16, "snare", 0.14, 0.36)
            for i, a in enumerate([2, 5.5, 7, 10, 13, 15] if fast else [0, 3.5, 6, 10, 14]):
                off = (
                    [12, 10, 7, 5, 2, 0]
                    if k in (4, 6) and j % 4 == 0
                    else [0, 0, 12, 0, 7, 0]
                )[i]
                self.play(
                    2,
                    a / 16,
                    "saw",
                    root + off,
                    0.24 if fast else 0.29,
                    0.313 if off < 10 else 0.245,
                )
        if k == 3:
            div = (4, 8, 12, 16)[j]
            for a in range(div):
                if j == 3 and a >= 14:
                    break
                gain = 0.14 + 0.03 * j + 0.10 * (a % 2 == 0)
                self.beat(a / div, "snare", gain, -0.17)
                self.beat(a / div, "snare", gain * 0.40, 0.62, 0.1875 * self.sec)
            self.rise(0.85, 0.11 + j * 0.038)
        if k == 5 and j >= 3:
            self.play(2, 0, "round", root, self.sec * 0.8, 0.28)
            if j == 7:
                self.rise(0.92, 0.19)
        if last:
            self.chord(ch, 0.067, 0.96)
            self.play(2, 0, "round", 42, 1.66, 0.34)
            return
        notes = (
            (66, 70, 73, 77)
            if j % 4 == 0
            else (ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[3] + 12)
        )
        for a, idx in enumerate(ARPEGGIO):
            if k == 5 and a % max(1, 8 - j) or k == 7 and a > 13 - j * 5:
                continue
            if k == 1 and a in (3, 4, 8, 12, 14):
                continue
            if k == 0 and a >= 5 + j * 3:
                continue
            if k == 3 and j == 3 and a >= 12:
                continue
            pitch = notes[idx]
            if k == 6 and a >= 8:
                pitch += 12 if pitch <= 75 else 0
            timbre = "pluck" if k in (0, 2, 5, 7) else "silk" if k in (1, 3, 4) else "ember"
            gain = 0.204 if a % 4 == 0 else 0.138
            self.play(0, a / 16, timbre, pitch, 0.28, gain, 0.3 * math.sin(0.55 * a))
            if k in (2, 6) or (k == 4 and j % 2 == 0):
                self.play(
                    0,
                    a / 16,
                    "pluck",
                    pitch,
                    0.34,
                    0.065,
                    -0.52 if a % 2 == 0 else 0.52,
                    0.1 * self.sec,
                )
        if k in (4, 6) and j % 2 == 1:
            for i, a in enumerate((0, 3, 6, 10)):
                self.play(0, a / 16, "gaze", ch[(3, 2, 1, 2)[i]] + 12, 0.83, 0.156, -0.38)
        if k == 7 and j == 2:
            self.play(2, 0, "round", 35, 1.48, 0.32)
