"""Counterlight. One three-three-two piano figure travels through ten sections."""

from .afterglow_cues import ARPEGGIO
from .second_wind_voices import synth


class Counterlight:
    """Write to the same four editable tracks as the other Arrangement tapes."""

    def __init__(self, desk):
        self.desk = desk
        # Keep the kit small. Change the placement and dynamics of the same strikes.
        self.hats = tuple(desk.soft("closed hat") for _ in range(4))
        self.open_hat = desk.hard("open hat")

    def write(self, section, j, n, root, chord):
        sections = (
            self.felt,
            self.shadow,
            self.trade,
            self.still_water,
            self.refrain,
            self.off_beat,
            self.anthem,
            self.acid,
            self.reprise,
            self.pickup,
        )
        sections[section](j, n, root, chord)

    def hats_on(self, j, steps, *, swing=0, open_steps=()):
        for i, step in enumerate(steps):
            opened = step in open_steps
            strike = self.open_hat if opened else self.hats[(i + j) % 4]
            level = 0.081 if step in (0, 6, 12) else 0.043
            self.desk.add(
                3,
                step / 16,
                strike,
                0.07 if opened else level,
                (-1) ** i * 0.46,
                swing if i % 2 else 0,
                noise=True,
            )

    def piano(self, chord, *, inner=0.20, bells=False):
        d = self.desk
        for step, degree in enumerate(ARPEGGIO[:8]):
            accent = step in (0, 3, 6)
            pitch = chord[degree] + 12
            if accent or inner:
                d.play(0, step / 8, "felt", pitch, 0.68, 0.37 if accent else inner, -0.18)
            if accent and bells:
                d.play(0, step / 8, "chime", pitch + 12, 0.72, 0.072, 0.38, 0.014)

    def felt(self, j, n, root, chord):
        d = self.desk
        self.piano(chord, bells=j > 1)
        if j >= 4:
            d.chord(chord[1:4], 0.041, 0.91, "wash")
            d.play(2, 0, "round", root, 0.88, 0.29)

    def swing(self, j, chord):
        """Push the right hand two thirds of the way through each beat."""
        d = self.desk
        for i, step in enumerate((0, 2, 3, 5, 6, 8, 9, 11)):
            degree = ARPEGGIO[7 - i if j % 2 else i]
            pitch = chord[degree] + 12
            if i == 5:
                pitch = chord[1] + 11
            d.play(0, step / 12, "electric", pitch, 0.34, 0.27 if i % 3 else 0.36, -0.2)
        for step in (2, 7):
            d.chord(chord[1:4], 0.11, 0.22, "finger", step / 12)

    def shadow(self, j, n, root, chord):
        d = self.desk
        self.swing(j, chord)
        d.trap_bass(root, (0, 9), 0.34)
        for step in (0, 6, 12):
            d.beat(step / 16, "kick", 0.63)
        for step in (4, 12):
            d.beat(step / 16, "rim", 0.4, 0.1, 0.016)
        self.hats_on(j, range(0, 16, 2), swing=0.033)

    def trade(self, j, n, root, chord):
        """The snare stays on beat three while the keys give the kit the floor."""
        d = self.desk
        if j < 4:
            self.swing(j, chord)
            d.trap_bass(root, (0, 9), 0.30)
        kicks = ((0, 7, 11), (0, 5, 10, 15), (0, 3, 11, 13), (0, 6, 12))
        for i, step in enumerate(kicks[j % 4]):
            d.beat(step / 16, "*kick", 0.70 if not i else 0.45)
        d.beat(0.5, "snare", 0.38, -0.11, 0.009)
        self.hats_on(j, (0, 2, 3.5, 6, 9, 10.5), swing=0.011)
        # Pressure wave's tightening fill and a dotted-eighth echo trade sides.
        if j % 4 == 3:
            for i, step in enumerate((12, 13, 13.5, 14, 14.5, 15)):
                d.beat(step / 16, "snare", 0.075 + 0.035 * i, (-1) ** i * 0.28)
        else:
            d.hat_triplet(0.75, self.hats)
        if j >= 4:
            for step in (1, 6) if j % 2 else (2, 9):
                for i, gain in enumerate((0.31, 0.17, 0.09)):
                    d.beat((step + 3 * i) / 16, "rim", gain, (-1) ** i * 0.55)

    def link(self, chord):
        """A reverse swell leaves the last beat to four ascending plucks."""
        d = self.desk
        for i, pitch in enumerate(chord[:3]):
            d.add(
                1,
                (5 + i) / 16,
                synth("gaze", pitch, 0.57)[::-1],
                0.15,
                (i - 1) * 0.59,
                midi=pitch,
            )
        for i, degree in enumerate((0, 2, 3, 1)):
            pitch = chord[degree] + (24 if i == 3 else 12)
            d.play(1, (12 + i) / 16, "pluck", pitch, 0.31, 0.26, -0.45 + 0.3 * i)

    def still_water(self, j, n, root, chord):
        d = self.desk
        d.chord(chord[:4], 0.046, 1.2, "pad")
        if j < n - 2:
            d.play(0, 0, "electric", chord[j % 2], 1.04, 0.31, -0.26)
            d.play(0, 0.375, "chime", chord[2] + 12, 1.24, 0.15, 0.4)
            if j % 2:
                d.play(0, 0.75, "chime", chord[1] + 12, 0.69, 0.11, -0.4)
        elif j == n - 2:
            # Split time. The plucked answer descends around the high bell.
            for step, pitch in zip((0, 5, 8, 14), chord[:4], strict=True):
                d.play(0, step / 16, "chime", pitch + 12, 0.62, 0.16, -0.22)
            for i, step in enumerate((2, 4, 7, 10, 12)):
                d.play(1, step / 16, "pluck", chord[(2, 1, 0, 3, 2)[i]], 0.29, 0.21, 0.42)
        else:
            d.play(0, 0, "chime", chord[0] + 12, 1.24, 0.20)
            self.link(chord)
            d.rise(0.75, 0.17)

    def refrain(self, j, n, root, chord):
        d = self.desk
        # The pluck runs twice as fast as Felt. Accent the first, fourth and seventh steps.
        d.chord(chord[:4], 0.058, 0.93, "pad")
        for step, degree in enumerate(ARPEGGIO):
            d.play(1, step / 16, "pluck", chord[degree], 0.32, 0.124, 0.39 * (-1) ** degree)
        kicks = (0, 4, 8, 12) if j % 4 != 3 else (0, 3, 7, 10, 14)
        for step in kicks:
            d.beat(step / 16, "*kick", 0.88 if step == 0 else 0.78)
        d.trance_bass(root, kicks, rolling=j >= 4)
        for step in (4, 12):
            d.beat(step / 16, "*clap", 0.38, -0.12, 0.009)
        self.hats_on(j, range(0, 16, 2), open_steps=(6, 14))
        hook = (2, 3, 4, 3, 1) if j % 2 else (0, 1, 2, 4, 3)
        for i, step in enumerate((0, 3, 6, 10, 12)):
            pitch = chord[hook[i]] + 12
            d.play(0, step / 16, "phonk", pitch, 0.32, 0.30 if i < 3 else 0.19, -0.16)
            d.play(0, step / 16, "gaze", pitch - 12, 0.5, 0.15, 0.33, 0.012)
        if j % 4 == 3:
            d.hat_triplet(0.875, self.hats)

    def off_beat(self, j, n, root, chord):
        d = self.desk
        # Drop the tempo feel in half. The rising pluck closes the last bar alone.
        final = j == n - 1
        d.chord(chord[:4], 0.073, 0.82, "wash")
        kicks = (0,) if final else (0, 5, 11, 14) if j % 2 else (0, 7, 13)
        for i, step in enumerate(kicks):
            d.beat(step / 16, "*kick", 0.86 if i == 0 else 0.65)
            d.play(2, step / 16, "sub", root, 0.65 if not i else 0.29, 0.56, late=0.016)
        if final:
            self.link(chord)
            return
        d.beat(0.5, "snare", 0.39, -0.18, 0.014)
        d.beat(0.5, "*clap", 0.21, 0.36, 0.041)
        self.hats_on(j, (0, 3, 6, 7.5, 11, 14))
        for i, step in enumerate((2, 6, 10, 14)):
            d.chord(chord[1:4], 0.11, 0.12, "gaze", step / 16)
            d.play(0, step / 16, "phonk", chord[3 - i], 0.32, 0.27, 0.16)

    def anthem(self, j, n, root, chord):
        d = self.desk
        d.play(2, 0, "drive", root, d.sec - 0.026, 0.41, late=0.016)
        d.chord(chord[:4], 0.067, 1.03, "pad")
        # Long octaves above the break. The high bell answers only on the repeat.
        hook = (2, 4, 3) if j % 2 else (0, 1, 3)
        for step, degree in zip((0, 6, 10), hook, strict=True):
            pitch = chord[degree] + 12
            d.play(0, step / 16, "gaze", pitch, 0.82, 0.23, -0.26)
            d.play(0, step / 16, "electric", pitch - 12, 0.72, 0.18, 0.31, 0.015)
        if j >= n - 4:
            # On the final four bars, let the opening piano answer the octaves.
            for step, degree in zip((0, 3, 6, 12), (0, 1, 2, 3), strict=True):
                d.play(0, step / 16, "felt", chord[degree] + 12, 0.68, 0.16, 0.18)
        elif j >= 4:
            for step, pitch in zip((5, 9, 14), chord[1:4], strict=True):
                d.play(0, step / 16, "chime", pitch + 24, 0.38, 0.09, 0.48)
        for step in (0, 3, 7, 10, 14) if j % 2 else (0, 6, 10, 13):
            d.beat(step / 16, "*kick", 0.79 if not step else 0.61)
        for step in (4, 12):
            d.beat(step / 16, "snare", 0.47, -0.11, 0.008)
            d.beat(step / 16, "*clap", 0.20, 0.34, 0.024)
        for step in (2.5, 9, 11.5):
            d.beat(step / 16, "snare", 0.09, 0.24)
        self.hats_on(j, (0, 2, 3, 5.5, 7, 8, 9, 11, 13, 14), open_steps=(2, 14))
        if j % 4 == 3:
            d.hat_triplet(0.875, self.hats)
        if j == n - 1:
            d.rise(0.85, 0.18)

    def acid(self, j, n, root, chord):
        d = self.desk
        for step in (0, 4, 8, 12):
            d.beat(step / 16, "*kick", 0.92)
            d.play(2, (step + 1) / 16, "sub", root, 0.35, 0.46)
            if step in (4, 12):
                d.beat(step / 16, "*clap", 0.4, -0.07, 0.009)
        self.hats_on(j, range(16), open_steps=(2, 6, 10, 14))
        # Keep the acid line low. Raise the right-hand answer after four bars.
        for step, degree in enumerate(ARPEGGIO):
            pitch = chord[degree]
            upper = step >= 8 and j >= 4
            d.play(1, step / 16, "pluck", pitch + (12 if upper else 0), 0.31, 0.15, 0.32)
            d.play(
                0,
                step / 16,
                "acid",
                pitch - 12,
                0.12,
                0.28 if step % 3 == j % 3 else 0.17,
                -0.21,
            )
        d.chord(chord[:4], 0.054, 0.91, "pad")
        if j % 4 == 3:
            d.hat_triplet(0.875, self.hats)

    def reprise(self, j, n, root, chord):
        d = self.desk
        # Bring Felt back at its original speed, then leave just the three accents.
        self.piano(chord, inner=0.20 * (1 - j / max(1, n - 1)))
        d.chord(chord[:4], 0.046 * (1 - j / n), 0.91, "wash")

    def pickup(self, j, n, root, chord):
        d = self.desk
        d.play(2, 0, "round", root, 0.48, 0.34)
        d.beat(0, "kick", 0.62)
        for step, degree in zip((0, 3, 6), (3, 2, 1), strict=True):
            d.play(0, step / 8, "felt", chord[degree] + 12, 0.68, 0.33)
