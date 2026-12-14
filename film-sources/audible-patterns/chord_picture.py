"""Two records play in turn. Their patch cables follow Python list identity."""

from math import exp

import skia
from PIL import Image

from chords import BAR, BEAT, SCENE, phrase
from duet_picture import (
    BLUE,
    CREAM,
    FPS,
    GOLD,
    INK,
    MINT,
    RED,
    WHITE,
    disc,
    heading,
    paint,
    polar,
    rect,
    text,
)
from hit_picture import NIGHT, PINK
from order_picture import CORAL, LIME, PLUM, TEAL

NOTES = {
    55: "G3",
    59: "B3",
    60: "C4",
    62: "D4",
    63: "E♭4",
    64: "E4",
    65: "F4",
    67: "G4",
}
# The code panels form a single session. Gold marks the operation under discussion.
PAGES = {
    "start": (
        "Which notes",
        "belong together?",
        "Each inner list holds one chord in MIDI notes.",
        "base = [[60, 64, 67],\n        [55, 59, 62]]\ntake = base.copy()",
        CREAM,
        BLUE,
    ),
    "outer": (
        "Two",
        "outer lists",
        "A shallow copy creates a new outer list.",
        "print(base == take)\nprint(base is take)",
        MINT,
        TEAL,
    ),
    "inner": (
        "One chord,",
        "two paths",
        "Both first slots point to the same list.",
        "print(base[0])\nprint(take[0])\nprint(base[0] is take[0])",
        GOLD,
        PLUM,
    ),
    "predict": (
        "Which E",
        "will move?",
        "Listen for E4 on beat two of each bar.",
        "print(base[0][1])\nprint(take[0][1])",
        CREAM,
        BLUE,
    ),
    "lower": (
        "Lower E",
        "to E-flat",
        "Change the middle note of the first chord.",
        "take[0][1] = 63\nprint(take[0])\nprint(base[0])",
        PINK,
        PLUM,
    ),
    "both": (
        "Both tracks",
        "changed",
        "Python wrote 63 into the list they share.",
        "print(base[0] is take[0])\nprint(base[0][1])\nprint(take[0][1])",
        MINT,
        TEAL,
    ),
    "restore": (
        "Put E",
        "back",
        "This time, edit the same note through base.",
        "base[0][1] = 64\nprint(take[0])",
        CREAM,
        BLUE,
    ),
    "split": (
        "Copy the",
        "first chord",
        "Give take its own copy of the first chord.",
        "take[0] = take[0].copy()\nprint(base[0] is take[0])",
        GOLD,
        PLUM,
    ),
    "equal": (
        "Same notes,",
        "separate lists",
        "== compares values. “is” checks for the same list.",
        "print(base[0] == take[0])\nprint(base[0] is take[0])",
        MINT,
        TEAL,
    ),
    "edit": (
        "Try the",
        "same edit",
        "Only the second track drops to E-flat.",
        "take[0][1] = 63\nprint(base[0])\nprint(take[0])",
        CREAM,
        BLUE,
    ),
    "solo": (
        "E, then",
        "E-flat",
        "Beat two now depends on which track plays.",
        "for track in (base, take):\n    print(track[0][1])",
        PINK,
        PLUM,
    ),
    "last": (
        "Who shares",
        "the ending?",
        "Follow the cables from slot 1 on each track.",
        "print(base[0] is take[0])\nprint(base[1] is take[1])",
        CREAM,
        TEAL,
    ),
    "append": (
        "Add F",
        "to the ending",
        "Both bars gain an F on the last eighth note.",
        "take[1].append(65)\nprint(take[1])\nprint(base[1])",
        GOLD,
        BLUE,
    ),
    "finish": (
        "Copy the chord",
        "you’ll edit",
        "The first chords differ. The ending stays shared.",
        "for i in (0, 1):\n    print(base[i] is take[i])",
        MINT,
        PLUM,
    ),
}


def results(s):
    a, b = s.base, s.take
    return {
        "start": ("base[0]", str(list(a[0])), "take[0]", str(list(b[0]))),
        "outer": ("==", str(a == b), "is", str(s.same_outer)),
        "inner": ("base[0]", str(list(a[0])), "Same list", str(s.shared[0])),
        "predict": ("base", str(a[0][1]), "take", str(b[0][1])),
        "split": ("Same notes", str(a[0] == b[0]), "Same list", str(s.shared[0])),
        "equal": ("==", str(a[0] == b[0]), "is", str(s.shared[0])),
        "last": ("Shared [0]", str(s.shared[0]), "Shared [1]", str(s.shared[1])),
        "append": ("base[1]", str(list(a[1])), "take[1]", str(list(b[1]))),
        "finish": ("Shared [0]", str(s.shared[0]), "Shared [1]", str(s.shared[1])),
    }.get(s.name, ("base[0][1]", str(a[0][1]), "take[0][1]", str(b[0][1])))


def editor(c, s, i, count, portrait, side):
    a, b, caption, code, paper, enamel = PAGES[s.name]
    c.clear(paper)
    x, w = (38, 1004) if portrait else (48, 858)
    for j, col in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (j % 2),
            21 + 22 * (j // 2),
            20,
            20,
            col if col != paper else INK,
            8 if j in (0, 3) else 2,
        )
    text(c, x + 58, 56, "Audible Patterns", 32, INK, "title")
    text(c, x + w, 56, "Python  /  Nested lists", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 147 if portrait else 176, w, a, b, 76, INK)
    text(c, x, 199 if portrait else 246, caption, 37, INK, limit=w)
    y, h = (220, 277) if portrait else (288, 427)
    rect(c, x, y, w, h, INK, 24)
    text(c, x + 28, y + 50, "Python", 34, MINT, "mono")
    text(c, x + w - 28, y + 50, "[chord][note]", 30, WHITE, "mono", align=1)
    lines = code.splitlines()
    step = 63 if portrait else 95
    top = y + 77 + (h - 80 - len(lines) * step) / 2
    focus = {
        "start": 2,
        "split": 0,
        "edit": 0,
        "lower": 0,
        "restore": 0,
        "append": 0,
        "inner": 2,
        "both": 0,
        "solo": 1,
        "finish": 1,
    }.get(s.name, side)
    for k, line in enumerate(lines):
        yy = top + k * step
        hot = k == focus
        if hot:
            rect(c, x + 12, yy, w - 24, step - 3, GOLD, 12)
        text(
            c,
            x + 28,
            yy + step / 2 + 13,
            line,
            46 if portrait else 49,
            INK if hot else WHITE,
            "mono",
            w - 56,
        )
    y, h = (510, 112) if portrait else (737, 213)
    r = results(s)
    for k in range(2):
        left = x + k * (w / 2 + 8)
        rect(c, left, y, w / 2 - 8, h, INK, 20)
        text(
            c,
            left + 23,
            y + (40 if portrait else 65),
            r[k * 2],
            31 if portrait else 36,
            (MINT, PINK)[k],
            "mono",
        )
        text(
            c,
            left + 23,
            y + (91 if portrait else 154),
            r[k * 2 + 1],
            42 if portrait else 57,
            WHITE,
            "mono",
            w / 2 - 54,
        )
    if not portrait:
        for j in range(count):
            rect(
                c,
                x + j * w / count,
                1000,
                w / count - 8,
                30 if i == j else 16,
                INK if i >= j else 0x4510162C,
                5,
            )
    return enamel


def deck(c, x, label, color, track, playing, ms, time, levels):
    c.save()
    c.translate(x, 192)
    angle = ms / BAR * 360
    events = tuple(phrase(track))
    at, _, _, note = next(e for e in reversed(events) if e[0] <= ms)
    sounding = playing and (ms < 3 * BEAT or ms - at < BEAT // 2)
    impact = exp(-(ms - at) / 125) if sounding else 0
    c.save()
    c.rotate(time * 12)
    for j in range(40):
        c.rotate(9)
        length = 8 + float(max(levels[j % 20])) * 26 if playing else 8
        rect(c, -5, 163, 10, length, color if j % 5 else GOLD, 5)
    c.restore()
    disc(c, 0, 5, 158, INK)
    disc(c, 0, 0, 158, WHITE if playing else color)
    disc(c, 0, 0, 151, INK)
    for r in range(94, 151, 10):
        disc(c, 0, 0, r, NIGHT, 3)
    for onset, chord, idx, pitch in events:
        dx, dy = polar(onset * 360 / BAR, 127)
        playing_now = sounding and at == onset
        disc(
            c,
            dx,
            dy,
            16 + 10 * impact if playing_now else 15,
            GOLD if playing_now else (MINT, PINK)[chord],
        )
        disc(c, dx, dy, 5, INK)
    if playing:
        c.drawLine(*polar(angle, 90), *polar(angle, 154), paint(WHITE, 5))
    c.save()
    c.rotate(time * 37 * (1 if label == "base" else -1))
    for j in range(10):
        c.rotate(36)
        c.drawOval(
            skia.Rect.MakeXYWH(-25, -92 - impact * 10, 50, 94),
            paint((color, CREAM, GOLD, CORAL, LIME)[j % 5]),
        )
    c.restore()
    disc(c, 0, 0, 62, INK)
    text(c, 0, 14, NOTES[note] if sounding else "•", 42, WHITE, "mono", align=0.5)
    c.restore()
    rect(c, x - 103, 371, 206, 65, GOLD if playing else INK, 32)
    text(c, x, 416, label, 43, INK if playing else WHITE, "mono", align=0.5)


def cable(c, start, end, color, on, p):
    x, y = start
    u, v = end
    path = skia.Path()
    path.moveTo(x, y)
    if v > 600:
        outside = 17 if x < 480 else 943
        path.cubicTo(outside, y + 10, outside, y + 40, outside, 532)
        path.cubicTo(outside, v, u - 100 if x < 480 else u + 100, v, u, v)
    else:
        path.cubicTo(x, y + 59, u, v - 48, u, v)
    c.drawPath(path, paint(INK, 19))
    c.drawPath(path, paint(color, 10))
    if on:
        measure = skia.PathMeasure(path, False)
        point, _ = measure.getPosTan(p * measure.getLength())
        disc(c, point.x(), point.y(), 11, WHITE)


def chord_row(c, x, y, index, notes, hit, impact):
    color = (MINT, PINK)[index]
    width = 128 + len(notes) * 80
    left = x - width / 2
    rect(c, left, y + 8, width, 88, INK, 20)
    rect(c, left, y, width, 88, color, 20)
    text(c, left + 14, y + 57, f"[{index}]", 38, INK, "mono")
    for j, n in enumerate(notes):
        pos = left + 144 + 80 * j
        selected = j == hit
        if selected:
            disc(c, pos, y + 44, 36 + 4 * impact, WHITE)
        rect(c, pos - 32, y + 12, 64, 64, GOLD if selected else INK, 13)
        text(c, pos, y + 57, str(n), 38, INK if selected else WHITE, "mono", align=0.5)


def patch(c, s, side, ms, elapsed):
    active = s.take if side else s.base
    at, current, key, _ = next(e for e in reversed(tuple(phrase(active))) if e[0] <= ms)
    age = ms - at
    if current == 1 and age >= BEAT // 2:
        key = None
    split = 0 if s.shared[0] else 1
    if s.name == "split":
        p = min(1, elapsed / 490)
        split = p * p * (3 - 2 * p)
    for j, x in enumerate((236, 724)):
        # The two outside leads always run to the shared second chord.
        sign = 2 * j - 1
        for k in (1, 0):
            start = (x + (119 if k else -119) * sign, 389)
            end = (
                (480 + sign * 178, 649) if k else (480 + sign * (85 + 159 * split), 483)
            )
            cable(
                c,
                start,
                end,
                (MINT, PINK)[k],
                key is not None and j == side and k == current,
                age / (BEAT if k == 0 else BEAT / 2),
            )
            disc(c, *start, 25, INK)
            text(
                c,
                start[0],
                start[1] + 12,
                str(k),
                32,
                (MINT, PINK)[k],
                "mono",
                align=0.5,
            )
    for j in (1, 0):
        track = (s.base, s.take)[j]
        if j and s.shared[0]:
            continue
        hit = key if current == 0 and (s.shared[0] or side == j) else None
        chord_row(
            c, 480 + (2 * j - 1) * 244 * split, 476, 0, track[0], hit, exp(-age / 100)
        )
    chord_row(c, 480, 605, 1, s.base[1], key if current == 1 else None, exp(-age / 100))


def picture(scenes, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    t = frame / FPS
    i, elapsed = divmod(frame * 1000 // FPS, SCENE)
    side, ms = divmod(elapsed, BAR)
    s = scenes[i]
    enamel = editor(c, s, i, len(scenes), portrait, side)
    if portrait:
        rect(c, 0, 638, w, 712, enamel)
        c.translate(70, 638)
        c.scale(0.98, 0.98)
    else:
        rect(c, 952, 0, 968, h, enamel)
        c.translate(956, 150)
        text(c, 48, -54, "5/4", 52, WHITE, "title")
        text(c, 909, -54, "3 beats  +  2 beats", 36, WHITE, "mono", align=1)
    deck(c, 236, "base", MINT, s.base, side == 0, ms, t, levels)
    deck(c, 724, "take", PINK, s.take, side == 1, ms, t, levels)
    patch(c, s, side, ms, elapsed)
    if portrait:
        text(c, 480, 181, "5/4", 42, WHITE, "title", align=0.5)
        text(c, 480, 226, "3 + 2", 27, WHITE, "mono", align=0.5)
    else:
        for j in range(5):
            x = 46 + j * 172 + (20 if j >= 3 else 0)
            rect(c, x, 750, 158, 100, GOLD if ms // BEAT == j else INK, 19)
            text(
                c,
                x + 79,
                820,
                str(j + 1),
                57,
                INK if ms // BEAT == j else WHITE,
                "mono",
                align=0.5,
            )
    remaining = len(scenes) * SCENE - frame * 1000 // FPS
    if remaining < 170:
        c.drawColor((int(255 * (1 - remaining / 170) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
