"""Instrument mechanisms follow the note dispatched on each beat."""

from math import cos, exp, pi, sin

import skia

from duet_picture import (
    CREAM,
    GOLD,
    INK,
    MINT,
    RED,
    burst,
    disc,
    paint,
    polygon,
    rect,
)
from hit_picture import PINK

COLORS = {"Keys": MINT, "Horn": GOLD, "Bell": PINK}
SHADOW = {"Keys": 0xFF138A89, "Horn": 0xFFE77428, "Bell": 0xFFD64877}


def oval(c, x, y, rx, ry, ink):
    c.drawOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), paint(ink))


def rod(c, a, b, width, ink):
    c.drawLine(*a, *b, paint(ink, width))
    for x, y in (a, b):
        disc(c, x, y, width / 2, ink)


def keyboard(c, note, pulse, time):
    for side in (-1, 1):
        a, b = (side * 111, 186), (-side * 107, 18)
        rod(c, a, b, 25, INK)
        rod(c, a, b, 10, MINT)
        rod(c, (a[0] - 28, 186), (a[0] + 28, 186), 14, INK)
    disc(c, 0, 102, 19, INK)
    disc(c, 0, 102, 11, GOLD)
    c.rotate(-6)
    rect(c, -174, -169, 348, 221, INK, 22)
    rect(c, -166, -162, 332, 205, SHADOW["Keys"], 15)
    rect(c, -166, -162, 332, 187, MINT, 15)
    rect(c, -150, -145, 300, 55, INK, 9)
    for j in range(6):
        x = -131 + 22 * j
        rod(c, (x, -134), (x, -103), 4, CREAM)
        rect(c, x - 8, -125 + 9 * sin(2 * time + j), 16, 10, RED if j % 2 else GOLD, 2)
    for j in range(10):
        h = 6 + abs(sin(j + 6 * time)) * (11 + 20 * pulse)
        rect(c, 13 + j * 9, -100 - h, 6, h, GOLD if j > 7 else MINT, 2)
    disc(c, 124, -118, 19, CREAM)
    rod(c, (124, -118), (124 + 12 * sin(time), -128), 5, INK)
    rect(c, -151, -80, 302, 96, INK, 6)
    target = {"G": 0, "A": 1, "B": 2, "D": 4}.get(note)
    for j in range(7):
        y = 10 * pulse if j == target else 0
        rect(c, -146 + j * 42, -75 + y, 39, 86 - y, GOLD if j == target else CREAM, 4)
        if j == target:
            disc(c, -127 + j * 42, -7, 9, RED)
    for j in (0, 1, 3, 4):
        rect(c, -117 + j * 42, -77, 23, 52, INK, 3)


def horn(c, note, pulse, time):
    c.translate(-22, 0)
    c.rotate(16 + 2 * sin(time * 3) - 5 * pulse)
    # The brass tubing follows one continuous path from mouthpiece to flare.
    path = skia.Path()
    path.moveTo(-141, -46)
    path.lineTo(11, -46)
    path.cubicTo(70, -46, 70, 59, 11, 59)
    path.lineTo(-65, 59)
    path.cubicTo(-143, 59, -143, 166, -65, 166)
    path.lineTo(26, 166)
    path.cubicTo(92, 166, 92, 122, 92, 72)
    path.lineTo(92, -91)
    for w, col in ((40, INK), (27, SHADOW["Horn"]), (13, GOLD), (4, CREAM)):
        c.drawPath(path, paint(col, w))
    rod(c, (-144, -65), (-144, -27), 21, INK)
    rod(c, (-144, -65), (-144, -27), 9, CREAM)
    for j in range(3):
        x = -84 + 39 * j
        y = -111 + 25 * pulse * (j in ((0, 2) if note == "E" else (1,)))
        rod(c, (x, y), (x, -56), 13, INK)
        rod(c, (x - 10, y), (x + 10, y), 17, INK)
        rod(c, (x - 10, y), (x + 10, y), 8, RED)
        rect(c, x - 18, -68, 36, 161, INK, 13)
        rect(c, x - 12, -60, 24, 143, GOLD, 8)
        rect(c, x - 8, -55, 7, 129, CREAM, 3)
        rect(c, x - 12, 24, 24, 14, SHADOW["Horn"])
    flare = skia.Path()
    flare.moveTo(75, -64)
    flare.quadTo(75, -124, 5, -171)
    flare.lineTo(179, -171)
    flare.quadTo(109, -124, 109, -64)
    flare.close()
    c.drawPath(flare, paint(GOLD))
    c.drawPath(flare, paint(INK, 7))
    polygon(c, [(42, -164), (66, -164), (88, -90)], CREAM)
    for r, col in ((94, INK), (87, GOLD), (76, INK), (69, SHADOW["Horn"]), (42, INK)):
        oval(c, 92, -171, r, r * 0.36, col)
    if note:
        for i in range(3):
            x = 92 + (i - 1) * 33
            rod(c, (x, -218), (x + (i - 1) * 15, -222 - 28 * pulse), 9, CREAM)


def bell(c, note, pulse, time):
    for w, col in ((26, INK), (13, PINK)):
        rod(c, (-137, 173), (-137, -176), w, col)
        rod(c, (-137, -176), (50, -176), w, col)
        rod(c, (8, -176), (8, -103), w, col)
    rect(c, -176, 161, 332, 36, INK, 13)
    rect(c, -168, 168, 316, 17, PINK, 6)
    c.translate(8, -120)
    c.rotate(14 * pulse * sin(21 * time))
    disc(c, 0, 0, 25, INK)
    disc(c, 0, 0, 15, GOLD)
    shell = skia.Path()
    shell.moveTo(-121, 195)
    shell.cubicTo(-62, 143, -114, 18, 0, 18)
    shell.cubicTo(114, 18, 62, 143, 121, 195)
    shell.close()
    c.drawPath(shell, paint(GOLD))
    c.drawPath(shell, paint(INK, 9))
    rod(c, (-52, 123), (-46, 87), 15, CREAM)
    disc(c, -37, 67, 8, CREAM)
    rect(c, -86, 142, 172, 17, SHADOW["Bell"], 5)
    oval(c, 0, 195, 133, 36, INK)
    oval(c, 0, 195, 127, 29, PINK)
    oval(c, 0, 198, 113, 19, INK)
    c.translate(0, 188)
    c.rotate((1 if note == "A" else -1) * 64 * pulse * cos(29 * time))
    rod(c, (0, 0), (0, 59), 13, INK)
    disc(c, 0, 59, 28, INK)
    disc(c, 0, 59, 21, GOLD)
    disc(c, -6, 53, 8, CREAM)


INSTRUMENTS = {"Keys": keyboard, "Horn": horn, "Bell": bell}


def instrument(c, name, x, y, scale, time, note, phase):
    c.save()
    c.translate(x, y)
    c.scale(scale, scale)
    pulse = exp(-4.5 * phase) if note else 0
    oval(c, 0, 195, 155, 15, 0x66000000)
    INSTRUMENTS[name](c, note, pulse, time)
    c.restore()


def sparks(c, x, y, phase, accent):
    # Scatter the accent behind the instrument and settle before the next beat.
    for j in range(13):
        angle = 2 * pi * j / 13 + phase * 0.33
        radius = 158 + 92 * (1 - (1 - phase) ** 3)
        c.save()
        c.translate(x + cos(angle) * radius, y + sin(angle) * radius * 0.84)
        c.rotate(phase * 125 + j * 29)
        burst(
            c,
            (20 if j % 2 else 14) * (1 - phase) ** 0.65,
            accent if j % 2 else CREAM,
            4,
        )
        c.restore()
