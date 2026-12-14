"""Animate a punched score and tuned bars from the strings each reader receives."""

from math import exp, sin

import skia
from PIL import Image

from duet_picture import (
    BLUE,
    CREAM,
    FPS,
    GOLD,
    INK,
    MINT,
    RED,
    VIOLET,
    WHITE,
    disc,
    heading,
    paint,
    polygon,
    rect,
    text,
)
from lesson import RATE
from revision_picture import code_size
from verse_music import LENGTH, PITCH, SLOTS, STEP

SPAN = LENGTH * FPS // RATE
PINK = 0xFFFFA4BB
OCEAN = 0xFF005D63
WINE = 0xFF891244
NIGHT = 0xFF261746
PLUM = 0xFF6025AD
STEEL = 0xFF354261
COLORS = dict(zip(PITCH, (PINK, GOLD, MINT, VIOLET, RED), strict=True))
THEME = {
    "hook": (CREAM, BLUE),
    "verse": (GOLD, OCEAN),
    "air": (VIOLET, NIGHT),
    "turn": (PINK, WINE),
    "lift": (MINT, PLUM),
    "close": (CREAM, BLUE),
}


def label(c, x, y, val, size, col=INK, kind="title", limit=None):
    text(c, x, y, val, size, col, kind, limit, align=0.5)


def editor(c, scene, port, index, count, side):
    x, w = (36, 1008) if port else (44, 868)
    for k, col in enumerate((RED, BLUE, INK, WHITE)):
        rect(c, x + k % 2 * 23, 18 + k // 2 * 23, 21, 21, col, 7)
    text(c, x + 60, 55, "Audible Patterns", 32, INK, "title")
    text(c, x + w, 54, "Python  /  Generators", 30, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 146 if port else 177, w, scene.title, scene.accent, 77, INK)
    text(c, x, 196 if port else 242, scene.hints[side], 38, INK, limit=w)
    y, h = (216, 340) if port else (275, 450)
    rect(c, x, y, w, h, INK, 24)
    lines = scene.code.splitlines()
    step = min(85, (h - 26) / len(lines))
    size = code_size(scene.code, w - 50, min(49, int(step * 0.79)))
    for i, line in enumerate(lines):
        cy = y + h / 2 + step * (i - (len(lines) - 1) / 2)
        active = i == scene.rows[side]
        if active:
            rect(c, x + 12, cy - step * 0.46, w - 24, step * 0.92, GOLD, 8)
        text(c, x + 25, cy + size * 0.33, line, size, INK if active else WHITE, "mono")
    y, h = (568, 121) if port else (750, 196)
    rect(c, x, y, w, h, INK, 23)
    for k, key in enumerate(("preview", "player")):
        left = x + w * k / 2
        if side == k:
            rect(c, left + 9, y + 9, w / 2 - 18, h - 18, STEEL, 15)
            cy = y + h * 0.34 - 10
            polygon(
                c, [(left + 29, cy - 12), (left + 29, cy + 12), (left + 49, cy)], GOLD
            )
        text(c, left + 65, y + h * 0.34, key, 32, GOLD if k == side else MINT, "mono")
        result = repr(scene.heard[k]) if k <= side else "…"
        text(c, left + 27, y + h * 0.8, result, 48, WHITE, "mono", limit=w / 2 - 60)
    if not port:
        for n in range(count):
            rect(
                c,
                x + n * w / count,
                999,
                w / count - 7,
                30 if n == index else 16,
                INK if n <= index else 0x4310162C,
                5,
            )


def rosette(c, x, y, r, angle, energy):
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    disc(c, 0, 0, r + 5, INK)
    for k in range(12):
        c.rotate(30)
        polygon(
            c,
            [(0, -r), (r * 0.44, -r * 0.67), (r * 0.13, 0), (0, 0)],
            (RED, PINK, GOLD, MINT)[k % 4],
        )
    disc(c, 0, 0, r * 0.58, INK)
    disc(c, 0, 0, r * (0.28 + 0.2 * energy), CREAM)
    disc(c, 0, 0, r * 0.14, INK)
    c.restore()


def bars(c, phrase, frame, port):
    """The striker touches its bar on the first frame at or after an attack."""
    height = 308 if port else 500
    base = height - 22
    width = 132 if port else 138
    rect(c, 5, height * 0.46, 932, 50, INK, 18)
    rect(c, 5, height * 0.68, 932, 48, INK, 18)
    for k, key in enumerate(PITCH):
        x = 105 + k * 183
        onset = [
            frame - slot * STEP * FPS / RATE
            for note, slot in zip(phrase, SLOTS)
            if note == key
        ]
        age = min((t for t in onset if t >= 0), default=99)
        until = min((-t for t in onset if t < 0), default=99)
        bounce = exp(-age / 5)
        hit = max(bounce, max(0, 1 - until / 6) ** 2)
        h = (190 - k * 15) if port else (330 - k * 26)
        y = base - h
        c.save()
        c.translate(x, y + 5 * bounce)
        c.rotate(2.6 * bounce * sin(age * 1.6))
        rect(c, -width / 2 - 4, 6, width + 8, h + 13, INK, 21)
        rect(c, -width / 2, 0, width, h, COLORS[key], 18)
        rect(c, -width / 2 + 10, 8, width - 20, 7, CREAM, 4)
        for sign in (-1, 1):
            disc(c, sign * width * 0.33, h - 24, 8, INK)
            disc(c, sign * width * 0.33, h - 24, 3, CREAM)
        label(c, 0, h * 0.55 + 14, key, 54 if port else 72)
        c.restore()
        r = 26 if port else 35
        cy = y - r - 4 - (1 - hit) * (29 if port else 43)
        c.drawLine(x, -13, x, cy, paint(INK, 18))
        c.drawLine(x, -13, x, cy, paint(CREAM, 7))
        if age < 10:
            for j in range(8):
                c.save()
                c.translate(x, y - 24)
                c.rotate(j * 45 + age * 2)
                rect(c, -4, -r - 12 - age * 4, 8, 26 * (1 - age / 10), GOLD, 4)
                c.restore()
        disc(c, x, cy, r + 5, INK)
        disc(c, x, cy, r, WHITE if age < 3 else COLORS[key])
        disc(c, x - 7, cy - 8, 7, WHITE)


def paper(c, phrase, frame, port):
    h = 205 if port else 298
    rect(c, 0, 0, 942, h, CREAM, 22)
    step = 824 / 32
    for i in range(32):
        x = 96 + i * step
        if i % 4 == 0:
            c.drawLine(x, 17, x, h - 17, paint(0x5E152047, 3))
        for y in (8, h - 15):
            rect(c, x - 5, y, 12, 7, INK, 2)
    gap = (h - 43) / 5
    for i, key in enumerate(reversed(PITCH)):
        y = 22 + gap * (i + 0.5)
        c.drawLine(66, y, 915, y, paint(0x3910162C, 2))
        label(c, 34, y + 10, key, 29, kind="mono")
        for note, slot in zip(phrase, SLOTS):
            if key != note:
                continue
            age = frame - slot * STEP * FPS / RATE
            r = gap * 0.42 + (exp(-age / 4) * 8 if age >= 0 else 0)
            disc(c, 96 + slot * step, y, r + 3, INK)
            disc(c, 96 + slot * step, y, r, COLORS[key])
            disc(c, 96 + slot * step, y, r * 0.35, INK)
    x = 96 + frame * step * RATE / (FPS * STEP)
    rect(c, x - 3, 4, 6, h - 8, RED, 3)
    disc(c, x, 11, 9, INK)
    if not phrase:
        rect(c, 188, h / 2 - 38, 622, 76, INK, 18)
        label(c, 499, h / 2 + 12, "Generator exhausted", 40, WHITE)


def picture(scenes, frame, portrait, levels):
    half, local = divmod(frame, SPAN)
    index, side = divmod(half, 2)
    s = scenes[index]
    phrase = s.heard[side]
    bg, enamel = THEME[s.section]
    if not phrase:
        enamel = NIGHT
    surface = skia.Surface(1080, 1350) if portrait else skia.Surface(1920, 1080)
    c = surface.getCanvas()
    c.clear(bg)
    editor(c, s, portrait, index, len(scenes), side)
    if portrait:
        rect(c, 0, 704, 1080, 646, enamel)
        c.translate(69, 721)
    else:
        rect(c, 953, 0, 967, 1080, enamel)
        c.translate(988, 35)
        c.scale(0.95, 0.95)
    y = 44 if portrait else 78
    power = min(1, float(max(levels[-1])) * 1.8)
    for x in (51, 891):
        rosette(c, x, y, 37 if portrait else 51, frame * (1 if x == 51 else -1), power)
    label(c, 471, y + 14, "Preview" if side == 0 else "Player", 44, WHITE)
    for j, level in enumerate(levels):
        h = 7 + min(1, float(max(level)) * 1.7) * (44 if portrait else 70)
        x = 138 + 20 * j if j < 10 else 611 + 20 * (j - 10)
        rect(c, x, y - h / 2, 13, h, GOLD if j % 3 == 0 else MINT, 5)
    c.translate(0, 93 if portrait else 190)
    bars(c, phrase, local, portrait)
    c.translate(0, 312 if portrait else 542)
    paper(c, phrase, local, portrait)
    left = len(scenes) * 2 * SPAN - frame
    if left < 11:
        c.drawColor((int(255 * (1 - left / 11) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
