"""The record is one bar. Its two rings are independent Python conditions."""

from functools import lru_cache
from inspect import getsource
from math import cos, exp, pi, sin

import numpy as np
import skia
from PIL import Image

from duet import GUITAR, PLUCKS, RIM, earlier, voices
from lesson import RATE, STEP_SAMPLES

INK = 0xFF10162C
CREAM = 0xFFFFF6DB
BLUE = 0xFF233ACA
GOLD = 0xFFFFC743
RED = 0xFFFF633A
MINT = 0xFF4FE5CC
VIOLET = 0xFFB29BFF
WHITE = 0xFFFFFCF3
TRACK_COLORS = {
    "guitar": RED,
    "plucks": MINT,
    "kick": GOLD,
    "rim": MINT,
    "snare": VIOLET,
}
FPS = 48
FRAMES_PER_SLOT = STEP_SAMPLES * FPS // RATE

# Keep the music in the running header. The headline names the Python operation.
CHAPTERS = (
    (
        0,
        "Two parts,",
        "one downbeat",
        "A tuple marks where the guitar chords start.",
        CREAM,
        BLUE,
        INK,
    ),
    (
        2,
        "Check each",
        "slot",
        "The loop prints True for each slot in the tuple.",
        GOLD,
        INK,
        INK,
    ),
    (
        4,
        "Start with",
        "an empty list",
        "The loop adds a slot each time a pluck plays.",
        INK,
        BLUE,
        CREAM,
    ),
    (
        6,
        "Append each",
        "match",
        "Watch the list grow at slots 1, 4 and 7.",
        BLUE,
        INK,
        CREAM,
    ),
    (
        8,
        "Group two",
        "patterns",
        "The Bar object stores a tuple for each drum.",
        MINT,
        INK,
        INK,
    ),
    (
        10,
        "Reuse the",
        "kick tuple",
        "Pass the same kick and a new snare to Bar.",
        VIOLET,
        INK,
        INK,
    ),
    (
        12,
        "Two independent",
        "checks",
        "Each if checks a different tuple.",
        CREAM,
        BLUE,
        INK,
    ),
    (
        14,
        "Collect the",
        "results",
        "list() collects each name the generator yields.",
        INK,
        RED,
        CREAM,
    ),
    (
        15,
        "What if",
        "both match?",
        "Which names will appear in the list?",
        INK,
        RED,
        CREAM,
    ),
    (
        16,
        "Build a new",
        "tuple",
        "Subtract one from each pluck’s slot number.",
        GOLD,
        BLUE,
        INK,
    ),
    (
        18,
        "One slot,",
        "two sounds",
        "Both tests pass at slot 0. You hear both sounds.",
        INK,
        BLUE,
        CREAM,
    ),
)


def polar(angle, radius):
    angle *= pi / 180
    return sin(angle) * radius, -cos(angle) * radius


@lru_cache
def paint(color, stroke=0):
    return skia.Paint(
        Color=color,
        AntiAlias=True,
        StrokeWidth=stroke,
        Style=skia.Paint.kStroke_Style if stroke else skia.Paint.kFill_Style,
    )


@lru_cache(maxsize=128)
def font(kind, size):
    family, style, backup = {
        "title": (
            "Avenir Next",
            skia.FontStyle(900, 5, skia.FontStyle.kUpright_Slant),
            "DejaVu Sans",
        ),
        "italic": ("Georgia", skia.FontStyle.BoldItalic(), "DejaVu Serif"),
        "body": (
            "Avenir Next",
            skia.FontStyle(600, 5, skia.FontStyle.kUpright_Slant),
            "DejaVu Sans",
        ),
        "mono": ("Menlo", skia.FontStyle.Bold(), "DejaVu Sans Mono"),
    }[kind]
    manager = skia.FontMgr.RefDefault()
    face = manager.matchFamilyStyle(family, style) or manager.matchFamilyStyle(
        backup, style
    )
    if face is None:
        raise ValueError(f"Install {backup} for the {kind} lettering.")
    f = skia.Font(face, size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setHinting(skia.FontHinting.kNone)
    return f


def text(canvas, x, y, value, size, color, kind="body", limit=None, align=0):
    f = font(kind, size)
    if limit and f.measureText(value) > limit:
        f = font(kind, int(size * limit / f.measureText(value)))
    canvas.drawString(value, x - align * f.measureText(value), y, f, paint(color))


def rect(c, x, y, w, h, color, r=0):
    c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, paint(color))


def disc(c, x, y, r, color, stroke=0):
    c.drawCircle(x, y, r, paint(color, stroke))


def polygon(c, points, color, stroke=0):
    c.drawPath(skia.Path.Polygon(points, True), paint(color, stroke))


def burst(c, r, color, count=12):
    polygon(
        c,
        [polar(i * 180 / count, r * (0.58 if i % 2 else 1)) for i in range(count * 2)],
        color,
    )


def mark(c, x, y, r, color, diamond):
    if diamond:
        polygon(c, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)], color)
    else:
        disc(c, x, y, r, color)


def flower(c, time, drums, outer, inner, rows):
    # Two independent spinning printing plates, one for each attack envelope.
    c.save()
    c.rotate(time * 21)
    if drums:
        for i in range(12):
            c.rotate(30)
            rect(c, -13, 32, 26, 53 + outer * 24, GOLD, 13)
        c.rotate(-time * 60)
        burst(c, 57 + inner * 37, MINT if rows[1] == RIM else VIOLET, 9)
    else:
        for i in range(6 if rows[0] else 0):
            c.rotate(60)
            c.drawOval(skia.Rect.MakeXYWH(-32, -104 - outer * 25, 64, 115), paint(RED))
        c.rotate(-time * 42)
        if rows[1]:
            burst(c, 76 + inner * 43 if rows[0] else 95 + inner * 33, MINT, 8)
        for i in range(8 if rows[1] else 0):
            c.rotate(45)
            disc(c, 0, -62 - inner * 41, 4, INK)
    disc(c, 0, 0, 33 + outer * 6, INK)
    disc(c, 0, 0, 18 + inner * 6, CREAM)
    disc(c, 0, 0, 7, INK)
    c.restore()


def shift_trails(c, time, row):
    """Ghost the original slots as the answers slide back by one eighth."""
    if not 32 <= time < 36 or row != GUITAR:
        return
    progress = min(1, (time % 2) * 1.65)
    radius = 167
    ring = skia.Rect.MakeLTRB(-radius, -radius, radius, radius)
    for original in PLUCKS:
        a = original * 45
        mark(c, *polar(a, radius), 11, INK, True)
        polygon(
            c,
            [
                polar(a, radius - 14),
                polar(a - 5, radius),
                polar(a, radius + 14),
                polar(a + 5, radius),
            ],
            MINT,
            2,
        )
        c.drawArc(ring, a - 90, -34 * progress, False, paint(MINT, 3))
        c.save()
        c.rotate(a - 34 * progress)
        polygon(c, [(-9, -radius), (6, -radius - 8), (6, -radius + 8)], MINT)
        c.restore()


def wheel(c, x, y, scale, time, bar, step, drums, sleeve):
    pos = int(step)
    phase = step - pos
    c.save()
    c.translate(x, y)
    c.scale(scale, scale)
    rows = (bar.kick, bar.rim or bar.snare) if drums else (bar.guitar, bar.plucks)
    colors = (GOLD, VIOLET if bar.snare else MINT) if drums else (RED, MINT)
    pulses = [exp(-phase * 3.6) if pos in row else 0 for row in rows]
    # Fine lines continue beneath the rotating peripheral index.
    for i in range(9):
        disc(c, 0, 0, 366 + i * 8, CREAM if sleeve != INK else BLUE, 1.3)
    disc(c, 0, 9, 360, INK)
    disc(c, 0, 0, 359, CREAM)
    disc(c, 0, 0, 353, INK)
    for i in range(128):
        a = i * 360 / 128
        c.drawLine(
            *polar(a, 336),
            *polar(a, 346 if i % 4 else 351),
            paint(CREAM, 1.4 if i % 4 else 3),
        )
    for radius in (272, 260, 212, 192, 142, 136):
        disc(c, 0, 0, radius, 0xFF515574, 1.6)
    for i in range(8):
        a = i * 45
        x0, y0 = polar(a, 305)
        if i == pos:
            disc(c, x0, y0, 26, CREAM)
        text(c, x0, y0 + 12, str(i), 35, INK if i == pos else CREAM, "mono", align=0.5)
        for k, (row, r, color) in enumerate(zip(rows, (236, 167), colors)):
            px, py = polar(a, r)
            active = i == pos and i in row
            if i in row:
                mark(c, px, py, 25 + pulses[k] * 11 * active, color, k)
                if active:
                    mark(c, px, py, 11, INK, k)
                    disc(c, px, py, 42 + phase * 8, WHITE, 2)
            else:
                disc(c, px, py, 6, 0xFF626988)
    shift_trails(c, time, bar.plucks)
    # Playhead leads the eye from the current number to the two voices.
    c.save()
    c.rotate(step * 45)
    polygon(c, [(-11, -366), (11, -366), (0, -341)], GOLD)
    c.drawLine(0, -278, 0, -132, paint(0xBCFFF6DB, 3))
    c.restore()
    flower(c, time, drums, *pulses, rows)
    c.restore()


@lru_cache
def voice_lines():
    # Keep the displayed generator in step with edits to the lesson.
    source = getsource(voices).splitlines()
    return (source[0], *source[-4:])


@lru_cache(maxsize=160)
def example(bar, b, slot):
    """Return the inputs, the Python excerpt and its value at this slot."""
    if b < 4:
        return (
            (("guitar", bar.guitar),),
            ("for slot in range(8):", "    print(slot in guitar)"),
            str(slot in bar.guitar),
        )
    if b < 8:
        hits = [i for i in range(slot + 1) if i in bar.plucks]
        return (
            (("plucks", bar.plucks),),
            (
                "hits = []",
                "for slot in range(8):",
                "    if slot in plucks:",
                "        hits.append(slot)",
            ),
            f"hits = {hits}",
        )
    if b < 12:
        drum = "rim" if b < 10 else "snare"
        return (
            (("kick", bar.kick), (drum, getattr(bar, drum))),
            (f"bar = Bar(kick=kick, {drum}={drum})", "list(bar.attacks(slot))"),
            str(list(bar.attacks(slot))),
        )
    if 16 <= b < 18:
        return (
            (("plucks", PLUCKS),),
            (*getsource(earlier).strip().splitlines(), "earlier(plucks)"),
            str(earlier(PLUCKS)),
        )
    return (
        (("guitar", bar.guitar), ("plucks", bar.plucks)),
        voice_lines(),
        str(list(voices(slot, bar.guitar, bar.plucks))),
    )


def heading(c, x, y, width, first, second, size, ink):
    span = font("title", size).measureText(first + " ") + font(
        "italic", size
    ).measureText(second)
    size = int(size * min(1, width / span))
    text(c, x, y, first, size, ink, "title")
    text(
        c,
        x + font("title", size).measureText(first + " "),
        y,
        second,
        size,
        ink,
        "italic",
    )


def assignment(c, x, y, name, row, slot, size, ink, accent):
    """Locate the current number inside a tuple, including the one-item comma."""
    value = f"{name} = {row}"
    f = font("mono", size)
    text(c, x, y, value, size, ink, "mono")
    if slot in row:
        left = x + f.measureText(value[: value.index(str(slot))])
        rect(
            c,
            left - 3,
            y - size * 0.84,
            f.measureText(str(slot)) + 6,
            size,
            accent if ink == CREAM else INK,
            5,
        )
        text(c, left, y, str(slot), size, INK if ink == CREAM else CREAM, "mono")


def code_panel(c, bar, played, b, slot, portrait, x, width, ink):
    # Hold the last chord's trace while its sound decays.
    hold = b == 19
    if hold:
        slot = 0
    inputs, lines, result = example(bar, b, slot)
    shift = 16 <= b < 18
    generator = 12 <= b < 16 or b >= 18
    if portrait:
        y, size = 291, 37
        line_y, leading = 924, 34
        code_ink = ink
        result_y = 1144
    else:
        rect(c, x, 290, width, 444, 0xFF19223D if ink == CREAM else INK, 22)
        x, width = x + 30, width - 60
        y, size = 346, 33
        line_y, leading = 421, 40
        code_ink = CREAM
        result_y = 702
        c.drawLine(x, 376, x + width, 376, paint(0xFF59637A, 2))
        c.drawLine(x, 653, x + width, 653, paint(0xFF59637A, 2))
    # Keep the assignments apart with either Menlo or DejaVu Sans Mono.
    total = sum(
        font("mono", size).measureText(f"{name} = {row}") for name, row in inputs
    )
    size = min(size, int(size * (width - 30) / total))
    for i, (name, row) in enumerate(inputs):
        left = (
            x
            if i == 0
            else x + width - font("mono", size).measureText(f"{name} = {row}")
        )
        assignment(
            c,
            left,
            y,
            name,
            row,
            None if shift else slot,
            size,
            code_ink,
            TRACK_COLORS[name],
        )

    # Keep the changing values in one place while the playhead moves.
    if not generator:
        leading = 40
        line_y += ((5 if portrait else 6) - len(lines)) * leading / 2
    for i, line in enumerate(lines):
        baseline = line_y + i * leading
        lit = None
        if 4 <= b < 8 and i >= 2 and slot in played.plucks:
            lit = MINT
        if generator and i:
            if i <= 2 and slot in played.guitar:
                lit = RED
            if i >= 3 and slot in played.plucks:
                lit = MINT
        if lit:
            rect(c, x, baseline - 28, 9, 32, lit if code_ink == CREAM else INK, 4)
        text(
            c,
            x + 20,
            baseline,
            line,
            33 if portrait and generator else 37,
            lit if lit and code_ink == CREAM else code_ink,
            "mono",
            width - 20,
        )
    label = "New tuple" if shift else "At slot 0" if hold else f"slot = {slot}"
    if generator:
        arg = "0" if hold else "slot"
        text(
            c,
            x + 20,
            1100 if portrait else 632,
            f"list(voices({arg}, guitar, plucks))",
            32,
            0xFFB9C8E8 if code_ink == CREAM else INK,
            "mono",
        )
    text(c, x, result_y, label, 35, code_ink, "mono")
    text(c, x + width, result_y, result, 37, code_ink, "mono", align=1)


def board(c, x, y, width, b, bar, pos):
    drums = 8 <= b < 12
    rows = (
        (
            ("Kick", bar.kick, GOLD),
            ("Rim", bar.rim, MINT) if b < 10 else ("Snare", bar.snare, VIOLET),
        )
        if drums
        else (("Guitar", bar.guitar, RED), ("Plucks", bar.plucks, MINT))
    )
    rect(c, x, y, width, 164, INK, 20)
    for k, (name, slots, color) in enumerate(rows):
        cy = y + 48 + 68 * k
        mark(c, x + 37, cy, 12, color, k)
        text(c, x + 62, cy + 11, name, 32, CREAM)
        cell = (width - 198) / 8
        for i in range(8):
            cx = x + 172 + cell * (i + 0.5)
            if pos == i:
                rect(c, cx - cell * 0.45, cy - 30, cell * 0.9, 60, CREAM, 10)
            if i in slots:
                mark(c, cx, cy, 20, color, k)
                if pos == i:
                    mark(c, cx, cy, 8, INK, k)
            else:
                disc(c, cx, cy, 4, INK if pos == i else 0xFF69728F)


def levels(stereo):
    """Peak envelope per bar, shared between the landscape and portrait meters."""
    return np.max(np.abs(stereo.reshape(-1, 128, STEP_SAMPLES * 8 // 128, 2)), axis=2)


def meter(c, envelope, step, x, y, width, ink):
    for i, (left, right) in enumerate(envelope):
        px = x + width * i / 128
        c.drawLine(
            px, y - 55 * float(left) - 1, px, y + 55 * float(right) + 1, paint(ink, 3)
        )
    px = x + width * step / 8
    c.drawLine(px, y - 48, px, y + 48, paint(RED, 5))
    polygon(c, [(px - 9, y - 54), (px + 9, y - 54), (px, y - 42)], RED)


def picture(bars, frame, portrait, peaks):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    b = frame // (8 * FRAMES_PER_SLOT)
    bar = bars[b].sounding()
    step = (frame / FRAMES_PER_SLOT) % 8
    pos = int(step)
    chapter = next(info for info in reversed(CHAPTERS) if b >= info[0])
    start, first, second, caption, page, sleeve, ink = chapter
    if b >= 18 and not bar.plucks:
        first, second = "One slot,", "one sound"
        caption = "The first branch takes the slot."
    age = time - start * 2
    c.clear(page)
    margin = 60 if portrait else 80
    width = 960 if portrait else 822
    # The record is laid out afresh for portrait so code stays at reading size.
    # Draw the disc in on a cut and release on the attack.
    distance = min(abs(time - k) for k in (8, 16, 20, 24, 28, 32, 36, 38))
    zoom = 1 - 0.16 * cos(distance * 14) * max(0, 1 - distance / 0.46) ** 2
    if portrait:
        rect(c, 0, 330, w, 558, sleeve)
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(0, 330, w, 558))
        wheel(c, 540, 609, 0.713 * zoom, time, bar, step, 8 <= b < 12, sleeve)
        for side in (-1, 1):
            c.save()
            c.translate(540 + side * 420, 609)
            c.rotate(-90)
            meter(c, peaks[b], step, -218, 0, 436, CREAM)
            c.restore()
        c.restore()
    else:
        rect(c, 975, 0, 945, h, sleeve)
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(975, 0, 945, h))
        wheel(c, 1447, 533, 1.12 * zoom, time, bar, step, 8 <= b < 12, sleeve)
        c.restore()
    for i, color in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            margin + 22 * (i % 2),
            38 + 22 * (i // 2),
            20,
            20,
            ink if color == page else color,
            8 if i in (0, 3) else 2,
        )
    text(c, margin + 60, 70, "Audible Patterns", 32, ink, "title")
    genre = (
        "Bossa nova"
        if b < 4
        else "Ambient trap"
        if b < 8
        else "Drums"
        if b < 12
        else "Duet"
    )
    text(
        c, margin + width, 69, f"{genre}  /  {b + 1:02} of 20", 25, ink, "mono", align=1
    )
    c.drawLine(margin, 101, margin + width, 101, paint(ink, 2))
    dx = round(40 * max(0, 1 - age / 0.38) ** 3)
    heading(
        c, margin + dx, 177 if portrait else 196, width - 40, first, second, 75, ink
    )
    text(c, margin, 230 if portrait else 253, caption, 35, ink, limit=width)
    board_y = 1160 if portrait else 813
    if not portrait and b < 12:
        c.save()
        c.translate(margin, 773)
        c.scale(1, 0.48)
        meter(c, peaks[b], step, 0, 0, width, ink)
        c.restore()
    code_panel(c, bars[b], bar, b, pos, portrait, margin, width, ink)
    board(c, margin, board_y, width, b, bar, pos)
    if not portrait:
        text(c, margin, 1040, "Python   /   120 BPM", 26, ink, "mono")
        text(
            c, margin + width, 1040, "4/4   •   eighth notes", 26, ink, "mono", align=1
        )
    if time > 39.42:
        alpha = int(255 * min(1, (time - 39.42) / 0.54) ** 2)
        c.drawColor((alpha << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
