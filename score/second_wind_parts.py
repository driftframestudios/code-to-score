"""Write each band's notes, kit and entrances in performance order."""

import math

import numpy as np

from tools.bumpers.cues import ANSWER, BAR_SECONDS
from tools.scores.palette import bell

from . import afterglow_voices as ag
from . import band, soundscapes
from .afterglow_cues import ARPEGGIO
from .second_wind_score import BRIDGE, LEADS, SONGS, H, progression
from .second_wind_voices import sample, synth

THEME = (66, 70, 73, 70, 77)


def sub_root(root):
    """Keep the chord root between C♯1 and C2, including inverted bass notes."""
    return 25 + (root - 25) % 12


def high_dance(k, j):
    return k in (4, 6) or k == 2 and j >= 4


class Tracks:
    """Mix each event once and keep the same attack for the editable score."""

    def __init__(self, seconds_per_bar, bars, bank, lanes=4):
        self.sec = seconds_per_bar
        self.length = sample(seconds_per_bar * bars)
        self.stems = np.zeros((lanes, self.length, 2), np.float32)
        self.kicks = []
        self.bank = bank
        self.events = [[] for _ in range(lanes)]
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


class Desk(Tracks):
    def __init__(self, key, bank):
        self.song = SONGS[key]
        super().__init__(self.song.bar, self.song.length, bank)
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
                "counterlight": 605,
            }[key]
        )

    def play(self, i, u, v, p, d, g, pan=0, late=0):
        self.add(i, u, synth(v, p, round(d, 3)), g, pan, late, midi=p, voice=v)

    def arrange(self, key):
        if key == "lead-sounds":
            self.compare()
            return
        if key == "counterlight":
            # Vary dynamics and placement while sharing the four cymbal samples.
            self.cymbals = tuple(self.soft("closed hat") for _ in range(4))
        write = {
            "counterlight": self.counterlight,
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
        """Keep the opening comparison intact as the band plays into a new bridge."""
        bars = tuple(
            H[symbol]
            for _, count, symbols, _ in self.song.parts
            for symbol in progression(symbols, count)
        )
        self._compare_leads()
        # Reuse the exact seeded hats on the back half, at different times.
        hats = [
            tuple(self.hard("open hat" if j % 2 else "closed hat") for j in range(8))
            for _ in range(8)
        ]
        for i, (root, notes) in enumerate(bars):
            self.b = i
            kit = hats[i % 8]
            if 8 <= i < 12:
                self._bridge(i - 8, root, notes, kit)
            else:
                self._riff_band(i, root, notes, kit)
                if 12 <= i < 15:
                    self._keys_answer(i - 12, kit)
        for track in range(4):
            tail = sample(0.031 if track == 0 else 0.034)
            self.stems[track, -tail:] *= np.linspace(1, 0, tail)[:, None]

    def _compare_leads(self):
        reference = sample(8 * self.sec)
        for voice in reversed(LEADS):
            self.stems[0].fill(0)
            self.events[0] = []
            for i in range(self.song.length):
                self.b = i
                for slot, pitch in self._riff(i):
                    x = (
                        soundscapes.voice("acid", pitch)
                        if voice == "acid"
                        else synth(voice, pitch, 0.49)
                    )
                    gain = (
                        (0.183 if slot % 4 == 0 else 0.137)
                        * 0.27
                        / np.sqrt(np.mean(x[:12000] ** 2))
                    )
                    self.place(0, slot / 16, x, gain, gain, pitch)
            # Measure against the old eight-bar ending, but let it ring into the bridge.
            head = self.stems[0, :reference].copy()
            tail = sample(0.031)
            head[-tail:] *= np.linspace(1, 0, tail)[:, None]
            level = float(0.084 / np.sqrt(np.mean(head**2)))
            self.stems[0] *= level
            for row in self.events[0]:
                row[2] *= level
                row[3] *= level
            self.leads[voice] = self.events[0]

    def _riff_band(self, bar, root, notes, hats):
        for s in [0, 4, 8, 12] if bar % 4 < 2 else [0, 5, 10, 14]:
            self.place(3, s / 16, self.hard("kick"), 0.29, 0.29)
        for s in [4, 12] if bar % 4 < 2 else [8]:
            self.place(3, s / 16, self.hard("clap"), 0.165, 0.165)
        for j, hat in enumerate(hats):
            pan = 0.21 * (-1) ** j
            self.place(3, j / 8, hat, 0.026 * (1 - pan), 0.026 * (1 + pan), noise=True)
        for p in notes:
            pan = (-1) ** p * 0.38
            self.place(
                1,
                0,
                synth("wash", p, 0.95 if bar == 15 else 1.9),
                0.017 * (1 - pan),
                0.017 * (1 + pan),
                p,
                voice="wash",
            )
        for s in (2, 6, 10, 14):
            self.place(
                2, s / 16, synth("sub", root, 0.212), 0.136, 0.136, root, voice="sub"
            )

    @staticmethod
    def _riff(bar):
        """Map the film rhythm to sixteenth notes, keeping room for the loop pickup."""
        if 8 <= bar < 12:
            # E flat, G minor, C minor and B flat with the original lead pitches.
            notes = (
                (63, 67, 70, 74),
                (67, 70, 74, 67),
                (60, 63, 67, 70),
                (70, 72, 74, 70),
            )[bar - 8]
            return tuple(
                (round(at * 16 / BAR_SECONDS), notes[tone])
                for at, tone, _ in BRIDGE.melody(bar - 8)
            )
        if bar == 15:
            return ((0, 60), (3, 63), (5, 67), (8, 72), (11, 70), (13, 67), (15, 63))
        if bar % 2:
            return ((0, 60), (3, 63), (5, 67), (7, 74), (10, 72), (13, 70), (14, 67))
        return ((0, 60), (2, 67), (3, 63), (6, 70), (8, 72), (11, 67), (14, 63))

    def _hat_triplet(self, at, hats):
        for i, hat in enumerate(hats[::2][:3]):
            self.add(3, at + i / 24, hat, 0.029 + 0.014 * i, 0.55 - i * 0.5, noise=True)

    def _bridge(self, bar, root, notes, hats):
        # Clear beats two and three of the last bar for the exposed lead.
        cut = bar == 3
        for i, beat in enumerate(BRIDGE.kick_times(bar)):
            at = beat / BAR_SECONDS
            if cut and at >= 0.25:
                continue
            self.place(3, at, self.hard("kick"), 0.29, 0.29)
            if i != 2:
                duration = 0.59 if i == 0 and not cut else 0.26
                self.play(2, at, "sub", root + (12 if i == 3 else 0), duration, 0.215)
        self.chord(notes, 0.038, 0.22 if cut else 0.94, "wash")
        if cut:
            for i in range(6):
                hit = self.hard("clap") if i % 2 else hats[i]
                self.add(
                    3,
                    0.75 + i / 24,
                    hit,
                    0.05 + 0.022 * i,
                    i * 0.13 - 0.4,
                    noise=i % 2 == 0,
                )
            return

        self.place(3, 0.5, self.hard("clap"), 0.165, 0.165)
        for i, hat in enumerate(hats):
            if (bar, i) in ((0, 7), (1, 3), (2, 5), (2, 7)):
                self._hat_triplet(i / 8, hats)
            else:
                offset = BRIDGE.hat_delay / BAR_SECONDS if i % 2 else 0
                self.add(
                    3,
                    i / 8 + offset,
                    hat,
                    0.038 if i % 2 else 0.018,
                    0.36 * (-1) ** i,
                    noise=True,
                )

    def _keys_answer(self, bar, hats):
        # Answer the lead on electric keys, alternating two inversions of Cm9.
        keys = (55, 58, 62, 63) if bar % 2 == 0 else (51, 55, 58, 62)
        for i, tone in enumerate(ANSWER):
            at = (2 * i + 1) / 16
            self.play(1, at, "electric", keys[tone], 0.23, 0.072, -0.32, 0.014)
            if i in (1, 4):
                self.play(
                    1, at, "electric", keys[(tone + 2) % 4] + 12, 0.34, 0.055, 0.36, 0.028
                )
        if bar == 2:
            self._hat_triplet(15 / 16 - 1 / 24, hats)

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

    def roll(self, at, count, span):
        """Pan a tightening run of hats across the gap before the next accent."""
        for i in range(count):
            self.beat(
                at + span * i / count, "closed hat", 0.035 + 0.011 * i, i / count - 0.5
            )

    def trap_bass(self, root, steps, gain):
        # Give the kick a 16 ms head start and release before the next attack.
        pitch = sub_root(root)
        lag = 0.016
        for i, step in enumerate(steps):
            stop = steps[i + 1] if i + 1 < len(steps) else 12
            duration = (stop - step) * self.sec / 12 - lag - 0.012
            level = gain if not i else gain * 0.82
            self.play(2, step / 12, "sub", pitch, duration, level, late=lag)
            # A short octave helps small speakers carry the attack.
            self.play(
                2,
                step / 12,
                "round",
                pitch + 12,
                min(0.24, duration),
                level * 0.41,
                late=lag,
            )

    def soul(self, j, root, chord, *, ending=False):
        # Twelve subdivisions keep the late rim on the second dotted quarter.
        final = ending and j == 3
        kicks = (0, 5, 9, 11) if final else (0, 4, 9) if j % 2 else (0, 7, 10)
        for i, step in enumerate(kicks):
            self.beat(step / 12, "kick", 0.65 if not i else 0.42)
        # Hold through the middle kick. Only the last turnaround follows every hit.
        self.trap_bass(root, kicks if final else (0, kicks[-1]), 0.31)
        self.beat(0.5, "rim", 0.32, 0.16, 0.019)
        if not final:
            self.chord(chord[:4], 0.052, 0.82, "wash")
            for i in range(6):
                self.beat(i / 6, "brush" if i % 3 == 0 else "closed hat", 0.058, -0.3)
            for step, voicing in ((0, chord[1:4]), (7, chord[2:5])):
                for i, p in enumerate(voicing):
                    self.play(1, step / 12, "electric", p, 0.54, 0.13, 0.37, 0.017 * i)
        if j % 2:
            self.roll(0.75, 6, 0.23)
        steps = (0, 3, 5, 9, 11) if final else (1, 3, 7, 10)
        for i, step in enumerate(steps):
            pitch = (73, 70, 68, 65, 66)[i] if final else chord[(2, 4, 3, 1)[i]]
            self.play(0, step / 12, "finger", pitch, 0.47, 0.23, -0.21, 0.009)
            if final or i % 2:
                self.play(0, step / 12, "electric", pitch, 0.32, 0.14, 0.32)

    def drag(self, j, root, chord, *, ending=False):
        # Half-time kit. Let the guitar breathe in reverse through the empty beats.
        final = ending and j == 3
        for i, step in enumerate((0, 6, 11, 14) if j % 2 else (0, 7, 13)):
            self.beat(step / 16, "*kick", 0.72 if not i else 0.48)
            self.play(
                2,
                step / 16,
                "sub",
                root + (7 if i == 1 else 0),
                0.68 if not i else 0.33,
                0.44,
            )
        self.beat(0.5, "snare", 0.39, -0.18, 0.014)
        self.beat(0.5, "*clap", 0.21, 0.36, 0.041)
        if not final:
            self.chord(chord[:4], 0.075, 0.95, "wash")
            for i, p in enumerate(chord[1:4]):
                self.add(
                    1, 0.25, synth("gaze", p, 1.48)[::-1], 0.18, (i - 1) * 0.61, midi=p
                )
            for i in (0, 3, 6, 10, 14):
                self.beat(i / 16, "closed hat", 0.071, 0.32)
        if j % 2:
            self.roll(0.75, 6, 0.24)
        pitches = (
            (78, 73, 70, 66) if final else (chord[3], chord[1] + 12, chord[2], chord[0])
        )
        for i, p in enumerate(pitches):
            at = (0, 6, 11, 14)[i] / 16
            self.play(0, at, "gaze", p, 0.58, 0.26, -0.28)
            self.play(0, at, "chime", p, 0.4, 0.11, 0.46, 0.026)

    def trance_bass(self, root, kicks, *, rolling=False):
        # Leave each kick clear. The offbeat carries the strongest note while
        # quiet sixteenths on either side keep the low pulse moving.
        pitch = sub_root(root)
        for start, stop in zip(kicks, (*kicks[1:], 16)):
            accent_at = min(start + 2, stop - 1)
            for step in range(start + 1, stop):
                accent = step == accent_at
                if not rolling and not accent:
                    continue
                duration = (1 if rolling else stop - step) * self.sec / 16 - 0.006
                self.play(2, step / 16, "round", pitch, duration, 0.48 if accent else 0.31)
                if accent:
                    self.play(2, step / 16, "saw", pitch + 12, 0.108, 0.102, late=0.004)

    def drift(self, j, root, chord, *, ending=False):
        # A clipped bell follows the house pluck over a displaced sub and kick.
        final = ending and j == 3
        if not final:
            self.chord(chord[:4], 0.047, 0.83, "pulsing pad")
        kicks = (0, 3, 7, 11, 14) if j % 2 else (0, 6, 10, 13)
        for i, step in enumerate(kicks):
            self.beat(step / 16, "*kick", 0.75 if i == 0 else 0.55)
        self.trance_bass(root, kicks, rolling=not final)
        for step in (4, 12):
            self.beat(step / 16, "*clap", 0.41, 0.08, 0.009)
        for step in range(0, 14, 2):
            self.beat(step / 16, "open hat" if step == 6 else "closed hat", 0.053, -0.28)
        if j % 2:
            self.roll(0.8125, 5, 0.18)
        for i, step in enumerate((0, 3, 6, 7, 11, 14)):
            pitch = 66 if final and i == 5 else chord[(0, 2, 3, 2, 4, 1)[i]]
            self.add(0, step / 16, bell(pitch, 0.29), 0.25, (-1) ** i * 0.22, midi=pitch)
            self.play(0, step / 16, "pluck", pitch + 12, 0.28, 0.13, -0.26, 0.018)
        if j == 3 and not ending:
            self.rise(0.43, 0.14)

    def velvet(self, k, j, n, root, ch):
        if k == 7 or (k == 5 and j >= 2) or (k == 1 and j >= 4):
            self.soul(j, root, ch, ending=k == 7)
            return
        full = k in (2, 4, 6)
        self.chord(ch[:4], 0.048 if full else 0.026)
        for part, gain in [(0, 0.072), (3, 0.055), (5, 0.047)]:
            if (k == 0 and j == 0 and part) or (k == 5 and part == 3):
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
        if (k > 0 or j == 3) and k != 5:
            # Sustain through the late rim. Leave the last beat open for the lift.
            if k == 3 and j == 3:
                self.play(2, 0, "sub", sub_root(root), self.sec * 0.66, 0.30)
            else:
                steps = (0, 8 if j % 2 else 10) if full else (0,)
                self.trap_bass(root, steps, 0.315 if full else 0.29)
        if full or k == 1 or (k == 0 and j >= 2) or (k == 3 and j < 2):
            for s in [0, 2.5, 4] if full else [0, 4.5]:
                self.beat(s / 6, "kick", 0.58 if s == 0 else 0.34)
            self.beat(3 / 6, "rim", 0.33, 0.04, 0.013)
            if full:
                self.beat(0.5, "snare", 0.2, -0.17, 0.021)
            if j % 2:
                self.beat(5.5 / 6, "rim", 0.12, -0.35)
        if k in (1, 2, 4, 6) or (k == 3 and j < 3):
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
        if k == 3:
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

    def bloom(self, k, j, n, root, ch):
        if k == 7 or (k == 1 and j < 4) or (k == 5 and j >= 2):
            self.drag(j, root, ch, ending=k == 7)
            return
        early = k == 0
        quiet = k in (3, 5) or early
        full = k in (2, 4, 6)
        high = k in (4, 6)
        self.chord(ch[:4], 0.067 if full else 0.039, 1.18, "wash")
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
        else:
            melody = [(0, ch[2] + 12), (6, ch[1] + 12)] if j < 3 else []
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
        if k == 7 or (k == 1 and 4 <= j < 8) or (k == 6 and j < 4):
            self.drift(j % 4, root, ch, ending=k == 7)
            return
        fast = k in (2, 4, 6)
        airy = (k == 0 and j == 0) or (k == 5 and j < 5)
        self.chord(ch[:4], 0.048 if fast else 0.033, 1.12, "pulsing pad" if fast else "pad")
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
            straight = high_dance(k, j)
            kicks = (
                (0, 4, 8, 12)
                if straight
                else (0, 3, 6, 10, 13)
                if j % 2
                else (0, 6, 10, 14)
            )
            for s in kicks:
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
            self.trance_bass(root, kicks, rolling=straight or (fast and j % 2 == 1))
        if k == 3:
            div = (4, 8, 12, 16)[j]
            for a in range(div):
                if j == 3 and a >= 14:
                    break
                gain = 0.14 + 0.03 * j + 0.10 * (a % 2 == 0)
                self.beat(a / div, "snare", gain, -0.17)
                self.beat(a / div, "snare", gain * 0.40, 0.62, 0.1875 * self.sec)
            self.rise(0.85, 0.11 + j * 0.038)
        if k == 5 and j in (3, 4):
            self.play(2, 0, "sub", sub_root(root), self.sec * 0.8, 0.26)
        if k == 5 and j == 7:
            self.rise(0.92, 0.19)
        notes = (
            (66, 70, 73, 77)
            if j % 4 == 0
            else (ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[3] + 12)
        )
        for a, idx in enumerate(ARPEGGIO):
            if k == 5 and a % max(1, 8 - j):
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
            timbre = "pluck" if k in (0, 2, 5) else "silk" if k in (1, 3, 4) else "ember"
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

    def counterlight(self, k, j, n, root, ch):
        """Recast the opening eight notes in swing and straight time."""
        if k == 0:
            for step, degree in enumerate(ARPEGGIO[:8]):
                accent = step in (0, 3, 6)
                pitch = ch[degree] + 12
                self.play(0, step / 8, "felt", pitch, 0.68, 0.37 if accent else 0.20, -0.18)
                if accent and j > 1:
                    self.play(0, step / 8, "chime", pitch + 12, 0.72, 0.072, 0.38, 0.014)
            if j >= 4:
                self.chord(ch[1:4], 0.041, 0.91, "wash")
                self.play(2, 0, "round", root, 0.88, 0.29)
            return
        if k == 3:
            self.chord(ch[:4], 0.046, 1.2, "pad")
            self.play(0, 0, "electric", ch[j % 2], 1.04, 0.31, -0.26)
            self.play(0, 0.375, "chime", ch[2] + 12, 1.24, 0.15, 0.4)
            if j % 2:
                self.play(0, 0.75, "chime", ch[1] + 12, 0.69, 0.11, -0.4)
            if j == n - 1:
                self.rise(0.75, 0.17)
            return
        if k == 7:
            self.play(2, 0, "round", root, 0.48, 0.34)
            self.beat(0, "kick", 0.62)
            for step, degree in zip((0, 3, 6), (3, 2, 1), strict=True):
                self.play(0, step / 8, "felt", ch[degree] + 12, 0.68, 0.33)
            return

        if k in (4, 6):
            self.counterlight_refrain(j, ch, returning=k == 6)
            self.trap_bass(root, (0, 4, 7, 10), 0.36)
            for step in (0, 4, 8, 12):
                self.beat(step / 16, "*kick", 0.8)
                if step in (4, 12):
                    self.beat(step / 16, "*clap", 0.45, -0.12, 0.009)
        elif k == 2 and j >= 4:
            # Four-bar trade. The same three accents now belong to the kit.
            for i in range(3 + j - 4):
                self.beat((8 + i) / 16, "snare", 0.12 + 0.039 * i, 0.16 * (-1) ** i)
            for step in (0, 3, 6):
                self.beat(step / 8, "kick", 0.61)
        else:
            self.counterlight_swing(j, root, ch, broken=k == 5)

        for step in range(8):
            strong = step in (0, 3, 6)
            late = 0.033 if step % 2 and k in (1, 2, 5) else 0
            self.add(
                3,
                step / 8,
                self.cymbals[(step + j) % 4],
                0.081 if strong else 0.043,
                (-1) ** step * 0.46,
                late,
                noise=True,
            )

    def counterlight_swing(self, j, root, ch, *, broken):
        """Push the right hand two thirds of the way through each beat."""
        for i, step in enumerate((0, 2, 3, 5, 6, 8, 9, 11)):
            degree = ARPEGGIO[7 - i if j % 2 else i]
            pitch = ch[degree] + 12
            # Chromatic lower neighbor resolves into the third accent.
            if i == 5:
                pitch = ch[1] + 11
            self.play(0, step / 12, "electric", pitch, 0.34, 0.27 if i % 3 else 0.36, -0.2)
        for step in (2, 7):
            self.chord(ch[1:4], 0.11, 0.22, "finger", step / 12)
        self.trap_bass(root, (0, 5, 9) if broken else (0, 9), 0.34)
        for step in (0, 5, 10, 13) if broken else (0, 6, 12):
            self.beat(step / 16, "kick", 0.63)
        for step in (4, 12):
            self.beat(step / 16, "snare" if broken else "rim", 0.4, 0.1, 0.016)

    def counterlight_refrain(self, j, ch, *, returning):
        self.chord(ch[:4], 0.053, 1.07, "pad")
        for step, degree in enumerate(ARPEGGIO):
            self.play(1, step / 16, "pluck", ch[degree], 0.32, 0.124, 0.39 * (-1) ** degree)
        hook = (2, 3, 4, 3, 1) if j % 2 else (0, 1, 2, 4, 3)
        for step, degree in zip((0, 3, 6, 10, 12), hook, strict=True):
            pitch = ch[degree] + 12
            self.play(0, step / 16, "gaze", pitch, 0.62, 0.19, -0.23)
            self.play(0, step / 16, "chime", pitch - 12, 0.6, 0.18, 0.31, 0.015)
        if returning:
            for step, pitch in zip((5, 9, 14), ch[1:4], strict=True):
                self.play(0, step / 16, "chime", pitch + 24, 0.38, 0.087, 0.48)
