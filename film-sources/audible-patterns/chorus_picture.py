"""Patch two mixes into their actual lead settings and follow both parts in time."""

from math import exp, pi, sin

import skia
from PIL import Image

from chorus_music import BAR, STEP, STEPS, notes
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
    rect,
    text,
)
from lesson import RATE
from revision_picture import code_size

PINK = 0xFFFFA9C3
OCEAN = 0xFF006461
WINE = 0xFF8E2446
VIOLET_INK = 0xFF442379
STEEL = 0xFF374361
PAIRS = {
    "hook": (CREAM, BLUE),
    "verse": (GOLD, VIOLET_INK),
    "rise": (MINT, OCEAN),
    "break": (VIOLET, VIOLET_INK),
    "bridge": (CREAM, WINE),
    "finale": (GOLD, BLUE),
}
EIGHTH = STEP * FPS // RATE
SPAN = STEPS * EIGHTH


def label(c, x, y, val, size, col=INK, kind="title", limit=None):
    text(c, x, y, val, size, col, kind, limit, align=0.5)


def editor(c, s, port, index, count):
    x, w = (36, 1008) if port else (44, 868)
    for k, col in enumerate((RED, BLUE, INK, PINK)):
        rect(c, x + k % 2 * 23, 18 + k // 2 * 23, 21, 21, col, 7)
    text(c, x + 60, 55, "Audible Patterns", 32, INK, "title")
    text(c, x + w, 54, "Python  /  dict.copy()", 30, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 148 if port else 184, w, s.title, s.emphasis, 78, INK)
    text(c, x, 199 if port else 253, s.hint, 38, INK, limit=w)
    y, h = (222, 303) if port else (294, 438)
    rect(c, x, y, w, h, INK, 23)
    lines = s.code.splitlines()
    step = min(79, (h - 25) / len(lines))
    size = code_size(s.code, w - 50, min(49, int(step * 0.77)))
    for i, line in enumerate(lines):
        cy = y + h / 2 + step * (i - (len(lines) - 1) / 2)
        if i == s.focus:
            rect(c, x + 12, cy - step * 0.46, w - 24, step * 0.92, GOLD, 9)
        text(
            c,
            x + 25,
            cy + size * 0.33,
            line,
            size,
            INK if i == s.focus else WHITE,
            "mono",
        )
    y, h = (537, 107) if port else (755, 194)
    rect(c, x, y, w, h, INK, 22)
    c.drawLine(x + 0.57 * w, y + 15, x + 0.57 * w, y + h - 15, paint(STEEL, 3))
    for left, title, val, col, space in (
        (x + 26, "Output" if index else "Parts", s.result, MINT, w * 0.57 - 49),
        (x + 0.57 * w + 26, "Playing", s.playing, PINK, w * 0.43 - 49),
    ):
        text(c, left, y + h * 0.33, title, 29 if port else 34, col, "mono")
        text(c, left, y + h * 0.83, val, 44 if port else 53, CREAM, "mono", limit=space)
    if not port:
        for i in range(count):
            rect(
                c,
                x + i * w / count,
                997,
                w / count - 8,
                34 if i == index else 16,
                INK if i <= index else 0x4010162C,
                5,
            )


def wire(c, x, y, u, v, color, t):
    """Run a pulse along the same cubic curve that joins the jacks."""
    path = skia.Path()
    path.moveTo(x, y)
    mid = (y + v) / 2
    path.cubicTo(x, mid, u, mid, u, v)
    c.drawPath(path, paint(INK, 20))
    c.drawPath(path, paint(color, 11))
    f = 3 * t * t - 2 * t**3
    g = 1.5 * t - 1.5 * t * t + t**3
    disc(c, x + (u - x) * f, y + (v - y) * g, 9, WHITE)


def jack(c, x, y, col):
    disc(c, x, y, 19, INK)
    disc(c, x, y, 13, col)
    disc(c, x, y, 7, INK)


def fader(c, x, y, h, gain, position, shared, playing):
    rect(c, x - 132, y + 6, 264, h, INK, 21)
    rect(c, x - 132, y, 264, h, CREAM, 21)
    if playing:
        rect(c, x - 128, y + 4, 256, h - 8, MINT, 17)
    label(c, x, y + 42, "Lead", 37)
    high, low = y + 75, y + h - 32
    rect(c, x - 64, high - 10, 20, low - high + 20, INK, 8)
    for j in range(7):
        rect(
            c,
            x - 105,
            high + (low - high) * j / 6 - 2,
            25 if j % 3 == 0 else 14,
            4,
            INK,
            2,
        )
    mid = low - (low - high) * position
    rect(c, x - 91, mid - 18, 74, 40, INK, 9)
    rect(c, x - 88, mid - 18, 68, 32, RED, 6)
    rect(c, x - 88, mid - 4, 68, 5, CREAM, 1)
    label(c, x + 48, (high + low) / 2 + 2, str(gain), 58)
    label(c, x + 47, (high + low) / 2 + 35, "gain", 26, kind="mono")
    if shared:
        for dx in (-63, 63):
            jack(c, x + dx, y, PINK)
    else:
        jack(c, x, y, PINK)


def patch(c, s, prior, local, port, levels):
    """Split one fader into two only when the dictionaries have separate identities."""
    top = 73 if port else 89
    fy, fh = (142, 177) if port else (205, 250)
    by = 345 if port else 495
    two = s.solo_lead is not None
    separate = two and not s.linked
    t = min(1, local / 18)
    ease = 1 - (1 - t) ** 3
    flow = (local % 40) / 40
    center = 480
    if separate:
        spread = 202 if not prior.linked else 140 + 62 * ease + 15 * sin(pi * t) ** 2
        left, right = center - spread, center + spread
    else:
        left = right = center
    buses = [("chorus", 206, -1), ("solo", 754, 1)] if two else [("chorus", 480, -1)]
    for name, x, d in buses:
        active = name == s.playing
        anchor = x - 92 * d if two else x
        dest = (left if d == -1 else right) + (63 * d if s.linked else 0)
        wire(c, anchor, top, dest, fy, PINK, flow)
        wire(c, x + 119 * d, top, 104 if d == -1 else 856, by, GOLD, flow)
        rect(c, x - 180, 0, 360, top, INK, 18)
        if active:
            rect(c, x - 174, 6, 348, top - 12, CREAM, 13)
            c.drawPath(
                skia.Path.Polygon(
                    [
                        (x - 148, top / 2 - 14),
                        (x - 126, top / 2),
                        (x - 148, top / 2 + 14),
                    ],
                    True,
                ),
                paint(INK),
            )
        label(c, x, top / 2 + 12, name, 37, INK if active else WHITE, "mono")
        jack(c, anchor, top, PINK)
        jack(c, x + 119 * d, top, GOLD)
    start = prior.lead
    fader(
        c,
        left,
        fy,
        fh,
        s.lead,
        start + (s.lead - start) * ease,
        s.linked,
        not separate or s.playing == "chorus",
    )
    if separate:
        prev = prior.solo_lead if prior.solo_lead is not None else s.solo_lead
        fader(
            c,
            right,
            fy,
            fh,
            s.solo_lead,
            prev + (s.solo_lead - prev) * ease,
            False,
            s.playing == "solo",
        )
    rect(c, 55, by, 850, 56 if port else 72, INK, 17)
    h = 56 if port else 72
    label(c, 480, by + h / 2 + 11, f"Bass    gain {s.bass}", 32, GOLD, "mono")
    for x in (104, 856):
        if x == 104 or two:
            jack(c, x, by, GOLD)
        for k in range(6):
            height = 8 + min(27, 42 * float(levels[-1 - k][int(x == 856)]))
            rect(
                c,
                (160 if x == 104 else 720) + k * 15,
                by + (h - height) / 2,
                9,
                height,
                GOLD,
                4,
            )


def flower(c, x, y, hue, r, turn, energy):
    c.save()
    c.translate(x, y)
    c.rotate(turn)
    for i in range(10):
        c.rotate(36)
        c.save()
        c.translate(0, -r * (0.52 + 0.1 * energy))
        c.scale(0.44, 1)
        disc(c, 0, 0, r * 0.43, hue if i % 2 else CREAM)
        c.restore()
    disc(c, 0, 0, r * 0.39, INK)
    disc(c, 0, 0, r * (0.19 + 0.11 * energy), hue)
    c.restore()


def roll(c, s, local, frame, port):
    h = 218 if port else 336
    rect(c, 0, 0, 960, h, INK, 24)
    start = 219
    dx = 706 / STEPS
    for i in range(4):
        rect(
            c,
            start + i * BAR * dx,
            12,
            dx * BAR - 5,
            h - 24,
            STEEL if i == local // (BAR * EIGHTH) else 0xFF212B48,
            14,
        )
        for j in (2, 4):
            x = start + dx * (i * BAR + j)
            c.drawLine(x, 28, x, h - 28, paint(0x667688A5, 2))
    c.drawLine(start, h / 2, 922, h / 2, paint(INK, 5))
    slot = local / EIGHTH
    for channel, y, col, gain, mid in (
        ("lead", h * 0.26, PINK, s.audible_lead, 78),
        ("bass", h * 0.74, GOLD, s.bass, 41),
    ):
        label(c, 146, y + 10, channel, 32, col, "mono")
        pulse = 0
        for part, at, n, length in notes(s.section):
            if channel != part:
                continue
            age = slot - at
            active = 0 <= age < length
            if active and gain:
                pulse = exp(-age * 1.8)
            ny = y - (n - mid) * (2.25 if port else 3.6)
            x = start + at * dx + 3
            w = length * dx - 8
            height = 16 if port else 22
            if gain:
                rect(c, x, ny - height / 2, w, height, WHITE if active else col, 7)
                if active:
                    disc(c, x + w / 2, ny, 7, RED)
            else:
                rect(c, x, ny - height / 2, w, height, 0xFF8292B4, 5)
                rect(c, x + 3, ny - height / 2 + 3, w - 6, height - 6, INK, 4)
        if gain:
            flower(
                c, 56, y, col, 43, frame * (0.93 if channel == "lead" else -0.8), pulse
            )
        else:
            disc(c, 56, y, 33, STEEL, 5)
            c.drawLine(34, y + 22, 78, y - 22, paint(PINK, 6))
    x = start + dx * slot
    rect(c, x - 3, 6, 6, h - 12, WHITE, 3)
    disc(c, x, 12, 9, MINT)


def picture(scenes, frame, portrait, levels):
    index, local = divmod(frame, SPAN)
    scene = scenes[index]
    paper, enamel = PAIRS[scene.section]
    if not scene.audible_lead:
        paper, enamel = PINK, WINE
    surface = skia.Surface(1080, 1350) if portrait else skia.Surface(1920, 1080)
    c = surface.getCanvas()
    c.clear(paper)
    editor(c, scene, portrait, index, len(scenes))
    if portrait:
        rect(c, 0, 660, 1080, 690, enamel)
        c.translate(60, 684)
    else:
        rect(c, 953, 0, 967, 1080, enamel)
        c.translate(987, 56)
        c.scale(0.935, 0.935)
    patch(c, scene, scenes[max(0, index - 1)], local, portrait, levels)
    c.translate(0, 426 if portrait else 635)
    roll(c, scene, local, frame, portrait)
    if not portrait:
        for j, level in enumerate(levels):
            size = 6 + float(max(level)) * 59
            rect(c, j * 48, 380 - size / 2, 40, size, CREAM, 5)
    left = len(scenes) * SPAN - frame
    if left < 13:
        c.drawColor((int(255 * (1 - left / 13) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
