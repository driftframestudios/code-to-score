"""Seven beat keys around the record, with both inputs above the played row."""

from math import exp

import skia
from PIL import Image

from changes import BAR, BEAT, BEATS, SCENE
from duet_picture import (
    BLUE,
    CREAM,
    FPS,
    GOLD,
    INK,
    MINT,
    RED,
    WHITE,
    burst,
    disc,
    heading,
    paint,
    polar,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK
from order_picture import CORAL, LIME, PLUM, TEAL

NOTES = {69: "A4", 72: "C5", 74: "D5", 76: "E5", 79: "G5"}
PAGES = {
    "first": (
        "Which change",
        "survives?",
        "Inside “lead”, each beat maps to a MIDI note.",
        'a = {"lead": {2: 69, 5: 72}}\nprint(a["lead"])',
        0,
        CREAM,
        BLUE,
    ),
    "answer": (
        "A second",
        "phrase",
        "Part B puts notes on beats four and seven.",
        'b = {"lead": {4: 76, 7: 74}}\nprint(b["lead"])',
        0,
        MINT,
        PLUM,
    ),
    "copy": (
        "Start with",
        "A",
        "Which notes will survive an update from B?",
        'mix = a.copy()\nprint(mix["lead"])',
        0,
        GOLD,
        TEAL,
    ),
    "replace": (
        "One key,",
        "one part",
        "Both use “lead”. An update replaces that whole part.",
        'mix.update(b)\nprint(mix["lead"])',
        0,
        PINK,
        PLUM,
    ),
    "missing": (
        "Where did",
        "A go?",
        "Beats two and five survive in A. Listen for the gaps.",
        'left = a["lead"]\nright = b["lead"]\nprint(left.keys() - right.keys())',
        2,
        CREAM,
        BLUE,
    ),
    "merge": (
        "Merge",
        "by beat",
        "The | operator combines the two beat maps.",
        "lead = left | right\nprint(lead)",
        0,
        MINT,
        TEAL,
    ),
    "time": (
        "Play in",
        "time order",
        "The keys arrived in a different order from the music.",
        "print(list(lead))\nprint(sorted(lead))",
        1,
        GOLD,
        PLUM,
    ),
    "conflict": (
        "Two notes,",
        "beat five",
        "B gains G5. The earlier merge still plays C5.",
        "right[5] = 79\nprint(left.keys() & right.keys())\nprint(lead[5])",
        0,
        CREAM,
        BLUE,
    ),
    "right": (
        "B plays",
        "G5",
        "For a shared key, the value on the right wins.",
        "lead = left | right\nprint(lead[5])",
        0,
        PINK,
        PLUM,
    ),
    "left": (
        "A plays",
        "C5",
        "Reverse the operands. Only beat five changes.",
        "lead = right | left\nprint(lead[5])",
        0,
        MINT,
        TEAL,
    ),
    "stack": (
        "Keep",
        "both notes",
        "Store both pitches in a tuple for beat five.",
        "notes = {k: (n,) for k, n\n         in lead.items()}\nnotes[5] = (left[5], right[5])\nprint(notes[5])",
        2,
        GOLD,
        BLUE,
    ),
    "finish": (
        "One beat,",
        "two voices",
        "Print both pitches before moving to the next key.",
        "for beat in sorted(notes):\n    for pitch in notes[beat]:\n        print(beat, pitch)",
        1,
        CREAM,
        PLUM,
    ),
}


def pitches(notes):
    return " + ".join(NOTES[n] for n in notes) or "—"


def header(c, s, i, count, portrait):
    a, b, hint, code, line, paper, enamel = PAGES[s.name]
    x, width = (37, 1006) if portrait else (47, 868)
    c.clear(paper)
    for j, col in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (j % 2),
            21 + 22 * (j // 2),
            20,
            20,
            col if col != paper else INK,
            7,
        )
    text(c, x + 57, 56, "Audible Patterns", 32, INK, "title")
    text(c, x + width, 56, "Python  /  Dictionaries", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 149 if portrait else 178, width, a, b, 76, INK)
    text(c, x, 197 if portrait else 242, hint, 37, INK, limit=width)
    y, h = (218, 306) if portrait else (280, 408)
    rect(c, x, y, width, h, INK, 24)
    text(c, x + 28, y + 47, "Python", 34, MINT, "mono")
    text(c, x + width - 28, y + 47, "beat → note", 31, CREAM, "mono", align=1)
    lines = code.splitlines()
    dy = min(79, (h - 79) / len(lines))
    for j, statement in enumerate(lines):
        cy = y + 61 + (h - 61) / 2 + dy * (j - (len(lines) - 1) * 0.5)
        if j == line:
            rect(c, x + 12, cy - dy * 0.47, width - 24, dy * 0.94, GOLD, 9)
        text(
            c,
            x + 27,
            cy + 13,
            statement,
            min(48, int(0.74 * dy)),
            INK if j == line else WHITE,
            "mono",
            width - 54,
        )
    if not portrait:
        for k in range(count):
            rect(
                c,
                x + k * width / count,
                1010,
                width / count - 9,
                26 if k == i else 14,
                INK if i >= k else 0x4510162C,
                5,
            )
    return enamel


def watch(c, s, x, y, w, h, portrait):
    rect(c, x, y, w, h, INK, 23)
    if s.name == "time":
        for i, (label, order) in enumerate(
            (("Insertion order", list(s.keys)), ("Playback order", sorted(s.keys)))
        ):
            left = x + 28 + (0 if portrait else i * w / 2)
            top = y + (i * h / 2 if portrait else 27)
            text(c, left, top + 56, label, 36, MINT if i == 0 else GOLD, "title")
            text(
                c,
                left,
                top + 122,
                str(order),
                47,
                WHITE,
                "mono",
                w - 50 if portrait else w / 2 - 40,
            )
        return
    text(c, x + 25, y + 50, "Beat 5", 39, GOLD, "title")
    text(c, x + w - 24, y + 50, "7/4", 36, WHITE, "mono", align=1)
    rows = (("A", s.left, MINT), ("B", s.right, PINK), ("Play", s.mix, GOLD))
    for j, (label, row, col) in enumerate(rows):
        n = row[4]
        if portrait:
            yy = y + 113 + 77 * j
            text(c, x + 25, yy, label, 34, col, "mono")
            text(c, x + w - 23, yy, pitches(n), 41, WHITE, "mono", w - 145, 1)
        else:
            xx = x + 27 + 268 * j
            text(c, xx, y + 118, label, 33, col, "mono")
            text(c, xx, y + 189, pitches(n), 46, WHITE, "mono", 260)
    c.drawLine(x + 23, y + 70, x + w - 23, y + 70, paint(NIGHT, 4))


def record(c, s, ms, time, levels):
    index = ms // BEAT
    now = s.mix[index]
    pulse = exp(-(ms % BEAT) / 133)
    disc(c, 0, 9, 248, INK)
    disc(c, 0, 0, 248, WHITE)
    disc(c, 0, 0, 241, INK)
    c.save()
    c.rotate(time * 13)
    for j in range(56):
        c.rotate(360 / 56)
        r = 14 + float(max(levels[j % 20])) * 56
        rect(c, -6, 253, 12, r, (MINT, PINK, GOLD, CREAM)[j // 14], 6)
    c.restore()
    for j in range(len(BEATS)):
        start = (j - 0.5) * 360 / 7
        c.drawArc(
            skia.Rect.MakeLTRB(-222, -222, 222, 222),
            start - 88,
            360 / 7 - 4,
            False,
            paint((MINT, MINT, PINK, PINK, GOLD, GOLD, GOLD)[j], 9),
        )
        x, y = polar(360 * j / 7, 179)
        on = j == index
        notes = s.mix[j]
        disc(c, x, y, 36 + 8 * pulse if on else 36, GOLD if on else NIGHT)
        text(c, x, y + 13, str(j + 1), 38, INK if on else WHITE, "mono", align=0.5)
        for k, n in enumerate(notes):
            a, b = polar(360 * j / 7 + (k - (len(notes) - 1) / 2) * 7, 126)
            disc(c, a, b, 8, MINT if n in s.left[j] else PINK)
    angle = ms / BAR * 360
    c.drawLine(*polar(angle, 215), *polar(angle, 246), paint(WHITE, 7))
    c.save()
    c.rotate(time * -29)
    for j in range(14):
        c.rotate(360 / 14)
        reach = 105 + pulse * 10
        c.drawOval(
            skia.Rect.MakeXYWH(-23, -reach, 46, reach),
            paint((CORAL, GOLD, CREAM, MINT, PINK, LIME, WHITE)[j % 7]),
        )
    c.rotate(time * 59)
    burst(c, 85, INK, 14)
    c.restore()
    disc(c, 0, 0, 64, INK)
    if len(now) == 2:
        for i, n in enumerate(now):
            text(c, 0, -5 + i * 40, NOTES[n], 36, (MINT, PINK)[i], "mono", align=0.5)
    else:
        text(c, 0, 16, pitches(now), 48, WHITE, "mono", align=0.5)


def matrix(c, s, ms):
    index = ms // BEAT
    rect(c, 0, 0, 916, 343, INK, 25)
    for r, (label, row, col) in enumerate(
        (("A", s.left, MINT), ("B", s.right, PINK), ("Play", s.mix, GOLD))
    ):
        yy = 105 + r * 90
        text(c, 20, yy + 11, label, 34, col, "mono")
        for j, notes in enumerate(row):
            x = 172 + j * 104 + (19 if j >= 2 else 0) + (19 if j >= 4 else 0)
            on = index == j
            if r == 0:
                text(c, x, 47, str(j + 1), 35, GOLD if on else WHITE, "mono", align=0.5)
                if j in (2, 4):
                    c.drawLine(x - 62, 26, x - 62, 317, paint(MUTED, 2))
            rect(c, x - 41, yy - 38, 82, 76, col if notes else NIGHT, 13)
            if on:
                c.drawRoundRect(
                    skia.Rect.MakeXYWH(x - 42, yy - 39, 84, 78), 14, 14, paint(WHITE, 5)
                )
            if len(notes) == 2:
                for k, n in enumerate(notes):
                    text(c, x, yy - 6 + k * 34, str(n), 32, INK, "mono", align=0.5)
            elif notes:
                text(c, x, yy + 14, str(notes[0]), 42, INK, "mono", align=0.5)
            else:
                disc(c, x, yy, 6, MUTED)
            if r == 2 and notes:
                for k, n in enumerate(notes):
                    source = 0 if n in s.left[j] else 1
                    # Trace the selected source along the edge of its column.
                    xx = x - 51 + k * 102
                    start = 105 + source * 90
                    hue = (MINT, PINK)[source]
                    edge = x - 34 + k * 68
                    c.drawLine(xx, start, edge, start, paint(hue, 6))
                    c.drawLine(xx, start, xx, yy, paint(hue, 6))
                    c.drawLine(xx, yy, edge, yy, paint(hue, 6))
                    if on:
                        disc(c, xx, start + (yy - start) * (ms % BEAT) / BEAT, 8, WHITE)


def picture(scenes, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    c0 = skia.Surface(w, h)
    c = c0.getCanvas()
    ms = frame * 1000 // FPS
    i, elapsed = divmod(ms, SCENE)
    phase = elapsed % BAR
    s = scenes[i]
    enamel = header(c, s, i, len(scenes), portrait)
    if portrait:
        rect(c, 0, 543, w, 807, enamel)
        watch(c, s, 550, 577, 485, 324, True)
        text(c, 791, 954, "2 + 2 + 3", 40, WHITE, "mono", align=0.5)
        c.save()
        c.translate(275, 761)
        c.scale(0.675, 0.675)
    else:
        watch(c, s, 47, 713, 868, 241, False)
        rect(c, 959, 0, 961, 1080, enamel)
        c.save()
        c.translate(1440, 324)
    record(c, s, phase, ms / 1000, levels)
    c.restore()
    if portrait:
        c.translate(68, 967)
        c.scale(1.03, 1.03)
    else:
        text(c, 1440, 667, "2   +   2   +   3", 37, WHITE, "mono", align=0.5)
        c.translate(981, 699)
    matrix(c, s, phase)
    remaining = len(scenes) * SCENE - ms
    if remaining < 190:
        c.drawColor((int(255 * (1 - remaining / 190) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        c0.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
