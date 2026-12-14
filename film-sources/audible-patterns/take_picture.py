"""Compare two rings on the record and follow the same notes across the slot grid."""

from functools import lru_cache
from inspect import getsource
from math import exp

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
    burst,
    disc,
    heading,
    paint,
    polar,
    polygon,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK
from takes import FIXED, TARGET, leaders, matches, score, totals

LIME = 0xFFDCFA76
TEAL = 0xFF005450
PLUM = 0xFF492198


PAGES = {
    "target": (
        "Which take",
        "wins?",
        "Listen for F, A, C, G on four steady beats.",
        CREAM,
        BLUE,
    ),
    "grid": ("Eight", "slots", "Each beat spans two slots. C starts at 4.", MINT, TEAL),
    "late": (
        "Take A",
        "delays C",
        "C starts at slot 5, a quarter second late.",
        GOLD,
        PLUM,
    ),
    "other": (
        "Take B",
        "changes pitch",
        "D lands on time where C should be.",
        PINK,
        BLUE,
    ),
    "notes": ("Pair", "the letters", "Each matching pair adds one point.", CREAM, TEAL),
    "slots": (
        "Pair",
        "the starts",
        "Compare slot 5 with the target slot, 4.",
        LIME,
        PLUM,
    ),
    "check": (
        "Now score",
        "B",
        "All four starts match. Which pitch changed?",
        MINT,
        BLUE,
    ),
    "rule": ("Set", "the weights", "How much should each match count?", VIOLET, TEAL),
    "pitch": (
        "Pitch",
        "counts twice",
        "Each matching pitch earns two points.",
        GOLD,
        BLUE,
    ),
    "timing": (
        "Timing",
        "counts twice",
        "Same takes. Which score is higher now?",
        CREAM,
        PLUM,
    ),
    "best": (
        "Keep",
        "every leader",
        "Save each name with the highest score.",
        MINT,
        TEAL,
    ),
    "equal": ("Equal", "weights", "Give every match one point.", PINK, BLUE),
    "both": ("A and B", "tie", "Both names belong in the result.", LIME, PLUM),
    "before": (
        "One late",
        "C",
        "Timing counts twice again. Listen for the gap.",
        CREAM,
        BLUE,
    ),
    "edit": (
        "Move C",
        "one slot",
        "Keep the notes. Start C on beat three.",
        GOLD,
        TEAL,
    ),
    "after": (
        "Score A",
        "again",
        "Keep the same weights. Did the lead change?",
        MINT,
        PLUM,
    ),
    "winner": (
        "A takes",
        "the lead",
        "One earlier start put A ahead of B.",
        PINK,
        BLUE,
    ),
    "end": (
        "One edit,",
        "two points",
        "Compare A before and after the edit.",
        CREAM,
        TEAL,
    ),
}


@lru_cache
def code(scene):
    name = scene.name
    if name == "target":
        return (f"TARGET = {TARGET!r}", "notes, slots = TARGET", "print(notes)"), 2
    if name == "grid":
        return ("for note, slot in zip(notes, slots):", "    print(note, slot)"), 1
    if name in ("late", "other"):
        return (
            f"{scene.label} = {scene.phrase!r}",
            f"notes, slots = {scene.label}",
            "print(notes[2], slots[2])",
        ), 2
    if name == "notes":
        return (*getsource(matches).splitlines(), "print(matches(A[0], TARGET[0]))"), 2
    if name in ("slots", "check"):
        label = scene.label
        return (
            f"notes, slots = {label}",
            "p = matches(notes, TARGET[0])",
            "t = matches(slots, TARGET[1])",
            "print(p, t)",
        ), 2 if name == "slots" else 1
    if name == "rule":
        return tuple(getsource(score).splitlines()), 4
    if name == "pitch":
        return (*getsource(totals).splitlines(), "print(totals(2, 1))"), 5
    if name == "best":
        return tuple(getsource(leaders).splitlines()), 4
    if name == "edit":
        return (
            "notes, slots = A",
            f"FIXED = (notes, {FIXED[1]!r})",
            "print(FIXED[1])",
        ), 1
    if name == "end":
        return (
            "before = score(A, 1, 2)",
            "after = score(FIXED, 1, 2)",
            "print(after - before)",
        ), 2
    pitch, timing = scene.weights
    result = name in ("both", "winner")
    return (
        f"pitch, timing = {pitch}, {timing}",
        "points = totals(pitch, timing" + (", FIXED" if scene.a == FIXED else "") + ")",
        "print(leaders(points))" if result else "print(points)",
    ), 2 if result else 1


def editor(c, x, y, w, h, scene):
    lines, active = code(scene)
    rect(c, x, y, w, h, INK, 24)
    text(c, x + 28, y + 50, "Python", 36, MINT, "mono")
    text(c, x + w - 28, y + 50, "takes.py", 31, CREAM, "mono", align=1)
    c.drawLine(x + 26, y + 68, x + w - 26, y + 68, paint(NIGHT, 3))
    gap = min(68, (h - 82) / len(lines))
    for i, line in enumerate(lines):
        cy = y + 68 + (h - 68 - gap * len(lines)) / 2 + gap * (i + 0.5)
        if i == active:
            rect(c, x + 12, cy - 0.47 * gap, w - 24, 0.94 * gap, GOLD, 8)
        text(
            c,
            x + 31,
            cy + 12,
            line,
            min(39, int(gap * 0.82)),
            INK if i == active else WHITE,
            "mono",
            w - 62,
        )


def readings(c, x, y, w, h, scene, slot):
    notes, slots = scene.phrase
    results = scene.results()
    if scene.name == "end":
        before = totals(*scene.weights)["A"]
        after = results["A"]
        fields = [
            ("Before", str(before)),
            ("After", str(after)),
            ("Change", f"+{after - before}"),
        ]
    elif results:
        first, second = scene.weights
        fields = [
            ("Take A", str(results["A"])),
            ("Take B", str(results["B"])),
            ("Leaders", " + ".join(leaders(results))),
        ]
        if scene.name in ("pitch", "timing", "equal", "before", "after"):
            fields[-1] = ("Pitch / timing", f"{first} / {second}")
    elif scene.name in ("notes", "slots", "check", "rule"):
        fields = [
            ("Take", scene.label),
            ("Pitch", f"{matches(notes, TARGET[0])} of 4"),
            ("Timing", f"{matches(slots, TARGET[1])} of 4"),
        ]
    elif scene.name == "grid":
        j = slot // 2
        fields = [
            ("Beat", str(j + 1)),
            ("Note", notes[j]),
            ("Start slot", str(slots[j])),
        ]
    else:
        fields = [
            ("Phrase", notes),
            ("3rd note", notes[2]),
            ("Start slot", str(slots[2])),
        ]
    rect(c, x, y, w, h, INK, 24)
    for j, (label, value) in enumerate(fields):
        px = x + w * (0.038 + 0.31 * j)
        text(c, px, y + h * 0.34, label, 31, MUTED, "mono", w * 0.30)
        text(c, px, y + h * 0.78, value, 58, (GOLD, PINK, MINT)[j], "title", w * 0.30)


def rosette(c, time, hit, slot, accent, full):
    # Interleaving shutters turn against the groove as a note opens.
    c.save()
    c.rotate(24 * time)
    for j in range(12):
        c.rotate(30)
        c.drawOval(
            skia.Rect.MakeXYWH(-15, -79 - hit * 25, 30, 80 + hit * 25),
            paint(accent if j % 2 else CREAM),
        )
    c.rotate(-61 * time)
    burst(c, 59 + hit * 12, RED if full else BLUE, 8)
    disc(c, 0, 0, 37, INK)
    c.restore()
    text(c, 0, 15, str(slot), 42, WHITE, "mono", align=0.5)


def slide(scene, time):
    # The C travels during the pickup and locks before beat three.
    if scene.name != "edit":
        return 0
    t = min(1, (time % 4) / 0.84)
    return 1 - t * t * (3 - 2 * t)


def record(c, scene, time, slot, phase, levels):
    _, slots = scene.phrase
    accent = GOLD if scene.label == "A" else PINK if scene.label == "B" else MINT
    hit = exp(-4.8 * phase) if slot in slots else 0
    full = scene.name in ("after", "winner", "end")
    c.save()
    c.rotate(time * 9)
    burst(c, 350 + hit * 18, 0x38FFFFFF, 36)
    for k in range(40):
        c.rotate(9)
        n = k if k < 20 else 39 - k
        height = 8 + float(max(levels[n])) * 42
        rect(c, -6, 313, 12, height, CREAM if k % 2 else accent, 5)
    c.restore()
    disc(c, 0, 12, 311, INK)
    disc(c, 0, 0, 310, CREAM)
    disc(c, 0, 0, 303, INK)
    for r in range(111, 273, 9):
        disc(c, 0, 0, r, NIGHT, 2)
    for j in range(96):
        a = j * 3.75
        c.drawLine(
            *polar(a, 289),
            *polar(a, 300 if j % 3 == 0 else 294),
            paint(CREAM if j % 3 == 0 else MUTED, 2),
        )
    sweep = (time % 2) * 180
    c.drawArc(
        skia.Rect.MakeLTRB(-300, -300, 300, 300),
        sweep - 127,
        37,
        False,
        paint(accent, 6),
    )
    c.save()
    c.rotate(sweep)
    polygon(c, [(0, -282), (-11, -308), (11, -308)], accent)
    c.restore()
    for j in range(8):
        deg = 45 * j
        x, y = polar(deg, 270)
        if j == slot:
            disc(c, x, y, 22, CREAM)
            c.drawLine(*polar(deg, 103), *polar(deg, 247), paint(CREAM, 4))
        text(c, x, y + 11, str(j), 31, INK if j == slot else CREAM, "mono", align=0.5)
        for radius, (letters, times), color in (
            (143, TARGET, MINT),
            (218, scene.phrase, accent),
        ):
            offset = slide(scene, time) if radius == 218 and j == 4 else 0
            x, y = polar(deg + 45 * offset, radius)
            if j in times:
                idx = times.index(j)
                size = 32 + 5 * hit if j == slot else 30
                if radius == 143:
                    polygon(
                        c, [(x, y - 39), (x + 39, y), (x, y + 39), (x - 39, y)], color
                    )
                else:
                    disc(c, x, y, size, color)
                text(c, x, y + 13, letters[idx], 36, INK, "title", align=0.5)
            elif not (j == 5 and radius == 218 and slide(scene, time) > 0.72):
                disc(c, x, y, 6, MUTED)
    rosette(c, time, hit, slot, accent, full)
    if full:
        for i in range(8):
            c.save()
            c.translate(*polar(45 * i + phase * 9, 328 + 50 * (1 - hit)))
            c.rotate(95 * phase)
            burst(c, (1 - phase) * 25, WHITE if i % 2 else accent, 4)
            c.restore()


def board(c, scene, slot, phase, compact, time):
    x, y, w, h = (523, 20, 535, 470) if compact else (40, 758, 890, 285)
    rect(c, x, y, w, h, INK, 24)
    label = "Reference" if scene.label == "Target" else "Take " + scene.label
    color = GOLD if scene.label == "A" else PINK if scene.label == "B" else MINT
    size = (w - 44) / 8
    for row, (title, (notes, slots), col) in enumerate(
        (("Target", TARGET, MINT), (label, scene.phrase, color))
    ):
        top = y + (24 + row * 198 if compact else 18 + row * 101)
        left = x + 23
        if compact:
            text(c, left, top + 31, title, 33, col, "title")
            text(
                c,
                x + w - 25,
                top + 31,
                "Inner" if row == 0 else "Outer",
                28,
                CREAM,
                "mono",
                align=1,
            )
            top += 58
        else:
            text(c, left, top + 38, title, 32, col, "title", 170)
            text(c, left, top + 72, "Inner" if row == 0 else "Outer", 26, CREAM, "mono")
            left += 185
            size = (w - 229) / 8
        floor = top + (106 if compact else 82)
        for k in range(8):
            rect(c, left + k * size, floor - 38, size - 6, 38, NIGHT, 8)
        for k in range(8):
            px = left + k * size
            if k in slots:
                if row and k == 4:
                    px += size * slide(scene, time)
                j = slots.index(k)
                raise_by = {"F": 0, "G": 6, "A": 12, "C": 21, "D": 27}[notes[j]]
                height = (
                    (76 if compact else 54)
                    + raise_by
                    + 12 * exp(-5 * phase) * (slot == k)
                )
                rect(
                    c,
                    px,
                    floor - height,
                    size - 6,
                    height,
                    WHITE if slot == k else col,
                    10,
                )
                text(
                    c,
                    px + (size - 6) / 2,
                    floor - 12,
                    notes[j],
                    37,
                    INK,
                    "title",
                    align=0.5,
                )
                if row and (notes[j], k) != (TARGET[0][j], TARGET[1][j]):
                    disc(c, px + (size - 6) / 2, floor - height + 15, 7, INK)
            if row:
                px = left + k * size
                text(
                    c,
                    px + (size - 6) / 2,
                    y + h - 19,
                    str(k),
                    28,
                    WHITE if k == slot else MUTED,
                    "mono",
                    align=0.5,
                )
                if k == slot:
                    rect(c, px, y + h - 10, size - 6, 5, col, 2)


def picture(scenes, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    i = frame // (4 * FPS)
    scene = scenes[i]
    slot = frame // (FPS // 4) % 8
    phase = time * 4 % 1
    first, second, caption, paper, enamel = PAGES[scene.name]
    c.clear(paper)
    x, width = (42, 996) if portrait else (54, 846)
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
    text(c, x + 59, 56, "Audible Patterns", 32, INK, "title")
    text(c, x + width, 56, "Python  /  Scoring", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 150 if portrait else 181, width, first, second, 75, INK)
    text(c, x, 201 if portrait else 246, caption, 36, INK, limit=width)
    if portrait:
        editor(c, x, 745, width, 402, scene)
        readings(c, x, 1163, width, 161, scene, slot)
        rect(c, 0, 220, 1080, 507, enamel)
        c.translate(0, 220)
        c.clipRect(skia.Rect.MakeXYWH(0, 0, 1080, 507))
    else:
        editor(c, x, 284, width, 461, scene)
        readings(c, x, 766, width, 208, scene, slot)
        for j in range(len(scenes)):
            rect(
                c,
                x + 47 * j,
                1016,
                40,
                29 if i == j else 17,
                INK if i >= j else 0x4510162C,
                5,
            )
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(950, 0)
    c.save()
    if portrait:
        c.translate(258, 252)
        c.scale(0.665, 0.665)
    else:
        c.translate(485, 374)
    record(c, scene, time, slot, phase, levels)
    c.restore()
    board(c, scene, slot, phase, portrait, time)
    fade = time - 4 * len(scenes) + 0.4
    if fade > 0:
        c.drawColor((int(255 * min(1, fade / 0.38) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
