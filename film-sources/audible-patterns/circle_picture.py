"""A rotating sequencer and an ordered trace beside the Python that made it."""

from functools import lru_cache
from inspect import getsource
from math import cos, exp, pi, sin

import skia
from PIL import Image

from circles import GOAL, START, decide, rotate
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
    polygon,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK

LIME = 0xFFDAFC73
PLUM = 0xFF492499
TEAL = 0xFF00605D
COLORS = {"D": MINT, "F": PINK, "A": GOLD, "E": LIME}
PAGES = {
    "opening": (
        "Are we going",
        "in circles?",
        "Can you move E to the front?",
        CREAM,
        BLUE,
    ),
    "goal": ("Start", "on E", "Keep D, F and A in that order.", LIME, PLUM),
    "slice": ("Move", "two notes", "Cut off D and F. Put them at the end.", GOLD, TEAL),
    "half": (
        "A comes",
        "first",
        "Move two more. Which note will start the bar?",
        MINT,
        BLUE,
    ),
    "back": ("Back", "to D", "Two edits brought the whole phrase back.", PINK, PLUM),
    "seen": ("Keep", "a set", "Save each phrase before you change it.", CREAM, TEAL),
    "stop": (
        "Stop",
        "the cycle",
        "Another move of two would give us A again.",
        GOLD,
        PLUM,
    ),
    "single": ("Move", "one note", "Start fresh. Allow two edits.", MINT, BLUE),
    "second": ("One edit", "left", "Which note will come first after F?", CREAM, TEAL),
    "limit": (
        "Out of",
        "edits",
        "The phrase is new. Both edits are spent.",
        PINK,
        PLUM,
    ),
    "reset": (
        "Try",
        "three edits",
        "Same start. Same move. One extra call.",
        GOLD,
        BLUE,
    ),
    "move": ("F comes", "first", "Save D F A E, then move D to the end.", MINT, TEAL),
    "last": ("One last", "turn", "Will the last edit put E first?", LIME, PLUM),
    "land": ("E on", "beat one", "Check the result before the limit.", CREAM, BLUE),
    "replay": (
        "Play",
        "it twice",
        "Repeat the music after the edits stop.",
        MINT,
        PLUM,
    ),
    "finale": (
        "Loop",
        "the music",
        "Three edits. Play the result as often as you like.",
        GOLD,
        TEAL,
    ),
}


@lru_cache
def code(take):
    """Show the active branch or a replay using this run’s values."""
    scene = take.scene
    notes = take.current.notes
    if scene == "opening":
        return (f'notes = "{START}"', "for note in notes:", "    print(note)"), 2
    if scene == "goal":
        return (f'GOAL = "{GOAL}"', f'notes = "{START}"', "print(notes == GOAL)"), 2
    if scene == "slice":
        return (
            f'notes = "{START}"',
            "step = 2",
            "print(notes[step:])",
            "print(notes[:step])",
        ), 2
    if scene in ("half", "second"):
        before = take.path[-2].notes
        lines = getsource(rotate).splitlines()
        return (*lines, f'notes = rotate("{before}", {take.step})', "print(notes)"), 1
    if scene in ("back", "seen"):
        return (
            "seen = set()",
            f'seen.add("{START}")',
            f'seen.add("{take.path[1].notes}")',
            f'print("{notes}" in seen)',
        ), 3 if scene == "back" else 2
    if scene in ("stop", "limit", "land"):
        lines = tuple(getsource(decide).splitlines())
        return lines, lines.index(f'        return "{take.current.action}"')
    if scene in ("single", "reset"):
        return (
            f'notes = "{notes}"',
            "step = 1",
            f"left = {take.current.left}",
            "seen = set()",
        ), 2
    if scene in ("move", "last"):
        return (
            'while decide(notes, seen, left) == "rotate":',
            "    seen.add(notes)",
            "    notes = rotate(notes, step)",
            "    left -= 1",
        ), 2 if scene == "move" else 3
    return (
        f'result = "{notes}"',
        "for bar in range(2):",
        "    for note in result:",
        "        print(note)",
    ), 3


def editor(c, x, y, w, h, take, beat):
    lines, active = code(take)
    if take.scene == "slice":
        active = 2 + beat // 4
    rect(c, x, y, w, h, INK, 24)
    text(c, x + 28, y + 49, "Python", 35, MINT, "mono")
    tag = "decide()" if take.scene in ("stop", "limit", "land") else "120 BPM"
    text(c, x + w - 28, y + 49, tag, 31, CREAM, "mono", align=1)
    c.drawLine(x + 26, y + 66, x + w - 26, y + 66, paint(NIGHT, 3))
    gap = min(66, (h - 84) / len(lines))
    for j, line in enumerate(lines):
        cy = y + 66 + (h - 66 - gap * len(lines)) / 2 + gap * (j + 0.5)
        if j == active:
            rect(c, x + 12, cy - gap * 0.48, w - 24, gap * 0.96, NIGHT, 8)
            rect(c, x + 12, cy - gap * 0.4, 7, gap * 0.8, GOLD, 3)
        text(
            c,
            x + 28,
            cy + 12,
            line,
            min(40, int(gap * 0.83)),
            GOLD if j == active else WHITE,
            "mono",
            w - 56,
        )


def readout(c, x, y, w, h, take, beat):
    now = take.current
    label = "notes"
    value = now.notes
    if take.scene == "goal":
        value = str(now.notes == GOAL)
        label = "notes == GOAL"
    elif take.scene == "slice":
        value = now.notes[2:] if beat < 4 else now.notes[:2]
        label = "notes[step:]" if beat < 4 else "notes[:step]"
    elif take.scene in ("back", "seen"):
        label = "notes in seen"
        value = str(now.notes in {s.notes for s in take.path[:-1]})
    elif take.scene in ("opening", "replay", "finale"):
        label = "note"
        value = now.notes[beat % 4]
    else:
        label = "return" if now.action != "rotate" else "notes"
        value = now.action if label == "return" else now.notes
    rect(c, x, y, w, h, INK, 24)
    for j, (key, val) in enumerate(
        ((label, value), ("Step", str(take.step)), ("Edits left", str(now.left)))
    ):
        px = x + (0.04, 0.53, 0.74)[j] * w
        text(c, px, y + h * 0.34, key, 33, MUTED, "mono")
        text(c, px, y + h * 0.78, val, 57, MINT if j == 0 else CREAM, "mono")


def polar(angle, r):
    return sin(angle) * r, -cos(angle) * r


def rotor(c, take, beat, phase, offset, time, level):
    """The whole ring turns on an edit. Four successive strikes play one bar."""
    notes = take.current.notes
    pos = beat % 4
    accent = COLORS[notes[pos]]
    hit = exp(-5 * phase)
    c.save()
    c.rotate(time * 6)
    burst(c, 366 + 12 * hit, 0x34FFFFFF, 32)
    c.restore()
    disc(c, 0, 12, 325, INK)
    disc(c, 0, 0, 321, CREAM)
    disc(c, 0, 0, 312, INK)
    for j in range(80):
        p = j * pi / 40
        x, y = polar(p, 293)
        u, v = polar(p, 304 if j % 5 == 0 else 299)
        c.drawLine(
            x, y, u, v, paint(accent if j % 5 == 0 else MUTED, 5 if j % 5 == 0 else 2)
        )
    for j in range(4):
        angle = j * pi / 2 + offset
        col = COLORS[notes[j]]
        c.save()
        c.rotate(angle * 180 / pi)
        bounds = skia.Rect.MakeLTRB(-201, -201, 201, 201)
        c.drawArc(bounds, -132, 84, False, paint(col if j == pos else NIGHT, 155))
        c.drawArc(bounds, -132, 84, False, paint(col, 8))
        for k in (-1, 1):
            c.rotate(34 * k)
            disc(c, 0, -202, 8, INK if j == pos else col)
            c.rotate(-34 * k)
        c.restore()
        x, y = polar(angle, 202)
        disc(c, x, y, 66 + hit * 8 if j == pos else 60, INK)
        disc(c, x, y, 54, col if j != pos else WHITE)
        text(c, x, y + 27, notes[j], 76, INK, "title", align=0.5)
    for j in range(20):
        c.save()
        c.rotate(18 * j + 35 * time)
        amp = float(max(level[j]))
        rect(c, -6, -82 - 38 * amp, 12, 13 + 38 * amp, accent, 5)
        c.restore()
    disc(c, 0, 0, 62, NIGHT)
    text(c, 0, 21, str(pos + 1), 63, WHITE, "mono", align=0.5)
    polygon(c, [(-27, -351), (27, -351), (0, -300)], INK)
    polygon(c, [(-19, -345), (19, -345), (0, -310)], GOLD)
    if take.current.action == "match":
        for j in range(12):
            a = j * pi / 6 + phase * 0.18
            x, y = polar(a, 342 + 56 * (1 - hit))
            c.save()
            c.translate(x, y)
            c.rotate(90 * phase)
            burst(c, 22 * (1 - phase), CREAM if j % 2 else accent, 4)
            c.restore()


def trace(c, take, beat, compact):
    # Preserve visit order here. The set in the lesson only answers membership.
    x, y, w = (533, 24, 518) if compact else (42, 799, 884)
    rect(c, x, y, w, 460 if compact else 244, INK, 26)
    text(c, x + 24, y + 50, "Edit history", 34, WHITE, "title")
    text(c, x + w - 24, y + 49, "Goal  " + GOAL, 31, LIME, "mono", align=1)
    for j, check in enumerate(take.path):
        active = j == len(take.path) - 1
        if compact:
            u, v = x + 22, y + 73 + 94 * j
            text(c, u, v + 52, "Start" if not j else f"Edit {j}", 29, CREAM, "mono")
            u += 142
            size = 78
        else:
            u, v = x + 21 + 212 * j, y + 132
            text(c, u, v - 24, "Start" if not j else f"Edit {j}", 30, CREAM, "mono")
            size = 49
        if take.current.action == "cycle" and check.notes == take.current.notes:
            c.drawRoundRect(
                skia.Rect.MakeXYWH(u - 5, v - 5, 4 * size + 6, 83),
                10,
                10,
                paint(GOLD, 4),
            )
        for k, note in enumerate(check.notes):
            px = u + k * size
            rect(c, px, v, size - 4, 73, COLORS[note] if active else NIGHT, 8)
            text(
                c,
                px + size / 2 - 2,
                v + 51,
                note,
                42,
                INK if active else COLORS[note],
                "title",
                align=0.5,
            )
            if active and beat % 4 == k:
                rect(c, px + 8, v + 61, size - 20, 6, INK, 3)


def stage(c, take, previous, beat, phase, time, level, compact):
    for j in range(30):
        for k in range(14 if compact else 26):
            disc(c, 12 + 39 * j, 14 + 43 * k, 2, 0x48FFFFFF)
    offset = 0
    if previous and len(take.path) > 1 and previous.current.notes != take.current.notes:
        shift = take.step
        t = min(1, (time % 4) / 0.42)
        offset = shift * pi / 2 * (1 - t) ** 3 * cos(t * pi)
    c.save()
    if compact:
        c.translate(265, 256)
        c.scale(0.65, 0.65)
    else:
        c.translate(485, 400)
    rotor(c, take, beat, phase, offset, time, level)
    c.restore()
    trace(c, take, beat, compact)


def picture(takes, frame, portrait, level):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    i = frame // (4 * FPS)
    beat = frame // (FPS // 2) % 8
    phase = time * 2 % 1
    take = takes[i]
    a, b, caption, paper, enamel = PAGES[take.scene]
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
    text(c, x + width, 56, "Python  /  Loops", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 150 if portrait else 181, width, a, b, 75, INK)
    text(c, x, 201 if portrait else 246, caption, 36, INK, limit=width)
    if portrait:
        extra = 44 if take.scene in ("stop", "limit", "land") else 0
        editor(c, x, 745, width, 381 + extra, take, beat)
        readout(c, x, 1142 + extra, width, 180 - extra, take, beat)
        rect(c, 0, 220, 1080, 507, enamel)
        c.translate(0, 220)
        c.clipRect(skia.Rect.MakeXYWH(0, 0, 1080, 507))
    else:
        editor(c, x, 284, width, 445, take, beat)
        readout(c, x, 750, width, 224, take, beat)
        for j in range(len(takes)):
            rect(
                c,
                x + 53 * j,
                1016,
                46,
                29 if i == j else 17,
                INK if i >= j else 0x4510162C,
                5,
            )
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(950, 0)
    stage(c, take, takes[i - 1] if i else None, beat, phase, time, level, portrait)
    fade = time - 4 * len(takes) + 0.43
    if fade > 0:
        c.drawColor((int(255 * min(1, fade / 0.41) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
