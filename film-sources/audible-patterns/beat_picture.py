"""Python on the left, a dispatch strip under the band and an eight-beat replay."""

from functools import lru_cache
from inspect import getsource
from math import pi, sin

import skia
from PIL import Image

from beat import DUO, TRIO, prepare, shared, turn
from beat_band import COLORS, instrument, sparks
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
from hit_picture import MUTED, NIGHT, PINK

LIME = 0xFFD7F778
PURPLE = 0xFF5030A6
TEAL = 0xFF064C52
PAGES = {
    "keys": (
        "Who gets the",
        "next beat?",
        "Six keyboard notes are ready.",
        CREAM,
        BLUE,
    ),
    "horn": (
        "Meet the",
        "horn",
        "Listen for E, then D. Remember that sound.",
        GOLD,
        PURPLE,
    ),
    "load": (
        "One shared",
        "queue",
        "All eight notes are ready. When will the horn play?",
        MINT,
        INK,
    ),
    "fifo": (
        "First in,",
        "first out",
        "Each beat takes one note from the left.",
        CREAM,
        BLUE,
    ),
    "wait": (
        "Six beats",
        "of waiting",
        "Beat seven starts three seconds into the take.",
        VIOLET,
        PURPLE,
    ),
    "separate": (
        "One queue",
        "per part",
        "Keep the notes in order inside each part.",
        GOLD,
        TEAL,
    ),
    "predict": (
        "Pass the",
        "turn",
        "After D, move Keys to the back. Which part is next?",
        PINK,
        INK,
    ),
    "rotate": (
        "Round",
        "robin",
        "The horn enters on beat two, half a second in.",
        CREAM,
        BLUE,
    ),
    "empty": (
        "Out of",
        "notes",
        "The horn finishes on beat four. Only the keys remain.",
        MINT,
        TEAL,
    ),
    "cost": (
        "Who waited",
        "longer?",
        "The second keyboard note moves from beat two to three.",
        VIOLET,
        INK,
    ),
    "before": (
        "Listen",
        "again",
        "One shared queue. Listen for the first horn note.",
        GOLD,
        PURPLE,
    ),
    "after": (
        "Same notes,",
        "new order",
        "One turn per active part. Listen for the horn.",
        GOLD,
        PURPLE,
    ),
    "bell": (
        "Add a",
        "bell",
        "Three parts are ready. Which gets beat four?",
        PINK,
        INK,
    ),
    "three": (
        "Back to",
        "the keys",
        "Keys, horn, bell. The keys get the fourth beat.",
        MINT,
        BLUE,
    ),
    "finish": (
        "Two parts",
        "finish",
        "The horn finishes on five. The bell finishes on six.",
        LIME,
        TEAL,
    ),
    "close": (
        "One beat",
        "per turn",
        "The keys play the last two notes in order.",
        CREAM,
        PURPLE,
    ),
}
SHARED = tuple(getsource(shared).splitlines())
TURN = tuple(getsource(turn).splitlines())
PREPARE = tuple(getsource(prepare).splitlines())
INIT = "queues, ready = prepare(parts)"
FIFO = (
    "line = shared(parts)",
    "while line:",
    "    name, note = line.popleft()",
    "    print(name, note)",
)
LOOP = (
    INIT,
    "while ready:",
    "    name, note = turn(queues, ready)",
    "    print(name, note)",
)


@lru_cache
def code(scene):
    if scene == "keys":
        return (
            "from collections import deque",
            f'keys = "{DUO["Keys"]}"',
            "for note in keys:",
            "    print(note)",
        )
    if scene == "horn":
        return (
            f'horn = "{DUO["Horn"]}"',
            "parts = {",
            '    "Keys": keys,',
            '    "Horn": horn,',
            "}",
        )
    if scene == "load":
        return SHARED
    if scene in ("fifo", "before"):
        return FIFO
    if scene == "wait":
        return (
            "order = [name for name, note",
            "         in shared(parts)]",
            'wait = order.index("Horn")',
            "print(wait * 0.5)",
        )
    if scene == "separate":
        return PREPARE
    if scene == "cost":
        return (
            "from beat import fifo, rotate",
            "a = [s.player for s in fifo(parts)]",
            "b = [s.player for s in rotate(parts)]",
            'print(a.index("Keys", 1) + 1)',
            'print(b.index("Keys", 1) + 1)',
        )
    if scene == "bell":
        return (
            "parts = {",
            *(f'    "{name}": "{notes}",' for name, notes in TRIO.items()),
            "}",
            INIT,
        )
    if scene in ("predict", "rotate", "empty", "finish"):
        return TURN
    return LOOP


def editor(c, x, y, w, h, take, beat):
    lines = code(take.scene)
    pos = min(len(lines) - 1, beat * len(lines) // 8)
    if take.scene == "keys":
        pos = 3 if beat >= 2 else beat
    if lines == TURN and take.strikes:
        s = take.strikes[beat]
        pos = 4 if s.player in s.ready else 3
    if lines in (FIFO, LOOP):
        pos = 2
    rect(c, x, y, w, h, INK, 24)
    text(c, x + 30, y + 52, "Python", 34, MINT, "mono")
    title = "deque" if lines in (SHARED, PREPARE, TURN) else "120 BPM"
    text(c, x + w - 30, y + 52, title, 31, CREAM, "mono", align=1)
    c.drawLine(x + 26, y + 72, x + w - 26, y + 72, paint(NIGHT, 3))
    gap = min(64, (h - 91) / len(lines))
    for j, line in enumerate(lines):
        cy = y + 72 + (h - 72 - gap * len(lines)) / 2 + gap * (j + 0.5)
        if j == pos:
            rect(c, x + 12, cy - 0.48 * gap, w - 24, 0.96 * gap, NIGHT, 8)
            rect(c, x + 12, cy - 0.43 * gap, 7, 0.86 * gap, GOLD, 3)
        text(
            c,
            x + 28,
            cy + 12,
            line,
            min(38, int(gap * 0.83)),
            GOLD if j == pos else WHITE,
            "mono",
            w - 56,
        )


def readout(take, beat):
    if take.scene == "load":
        return "Order received", "D B A G A D   E D", "Keys first, then horn"
    if take.scene in ("separate", "predict", "bell"):
        names = TRIO if take.scene == "bell" else DUO
        return "ready", "   ".join(names), "Take the first name from the left."
    if beat >= len(take.strikes):
        return "Sound check", "Part complete", "One note per beat"
    strike = take.strikes[beat]
    head = f"Beat {beat + 1}     {strike.player}   {strike.note}"
    if take.scene in ("fifo", "wait", "before"):
        row = " ".join(s.note for s in take.strikes[beat + 1 :]) or "Empty"
        return head, row, "Notes left in the shared queue"
    if take.scene in ("keys", "horn"):
        return (
            head,
            " ".join(s.note for s in take.strikes),
            "Listen to the " + strike.player.lower() + ".",
        )
    return head, "   ".join(strike.ready) or "Empty", "Next in ready"


def panel(c, x, y, w, h, take, beat):
    head, result, caption = readout(take, beat)
    rect(c, x, y, w, h, INK, 23)
    color = COLORS[take.strikes[beat].player] if beat < len(take.strikes) else MINT
    text(c, x + 30, y + 52, head, 37, color, "mono", w - 60)
    c.drawLine(x + 26, y + 71, x + w - 26, y + 71, paint(NIGHT, 3))
    text(c, x + 30, y + h * 0.53, caption, 32, MUTED, "body", w - 60)
    text(c, x + 30, y + h * 0.84, result, 51, CREAM, "mono", w - 60)


def strip(c, take, beat, phase, compact):
    y = 414 if compact else 839
    height = 78 if compact else 148
    for j in range(8):
        x = 24 + j * 115
        played = j <= beat and j < len(take.strikes)
        active = j == beat and played
        bg = COLORS[take.strikes[j].player] if played else NIGHT
        top = y - 10 * sin(phase * pi) if active else y
        rect(c, x, top + 7, 104, height, INK, 15)
        rect(c, x, top, 104, height, bg, 15)
        if active:
            c.drawRoundRect(
                skia.Rect.MakeXYWH(x - 2, top - 2, 108, height + 4),
                16,
                16,
                paint(WHITE, 4),
            )
        if played:
            s = take.strikes[j]
            text(
                c,
                x + 52,
                top + (31 if compact else 78),
                s.player,
                27,
                INK,
                "mono",
                99,
                0.5,
            )
            text(
                c,
                x + 52,
                top + (68 if compact else 130),
                s.note,
                40 if compact else 50,
                INK,
                "title",
                align=0.5,
            )
        if not compact or not played:
            text(
                c,
                x + 52,
                top + (51 if compact else 37),
                str(j + 1),
                34 if compact else 28,
                INK if played else MUTED,
                "mono",
                align=0.5,
            )


def stage(c, take, time, beat, phase, level, compact):
    trio = take.scene in ("bell", "three", "finish", "close")
    players = TRIO if trio else DUO
    xs = (156, 480, 804) if trio else (245, 715)
    scale = (0.67 if trio else 0.72) if compact else (0.815 if trio else 1.16)
    if take.scene == "bell":
        # Open the gap for the third player on the pickup.
        t = min(1, (time % 4) / 0.84)
        slide = (1 - t) ** 3
        xs = (156 + 89 * slide, 480 + 235 * slide, 804 + 478 * slide)
        scale += (0.05 if compact else 0.345) * slide
    center = 192 if compact else 455
    active = take.strikes[beat] if beat < len(take.strikes) else None
    for j in range(18):
        for row in range(9 if compact else 17):
            disc(c, 6 + j * 56, 19 + row * 61, 2.2, 0x45FFFFFF)
    if not compact:
        rect(c, 29, 41, 902, 103, INK, 20)
        text(c, 57, 108, "Beat", 38, CREAM, "title")
        for j in range(8):
            x = 236 + 91 * j
            disc(c, x, 92, 34 if beat == j else 27, GOLD if beat == j else NIGHT)
            text(
                c,
                x,
                104,
                str(j + 1),
                32,
                INK if beat == j else WHITE,
                "mono",
                align=0.5,
            )
    for i, (name, x) in enumerate(zip(players, xs)):
        on = active and active.player == name
        col = COLORS[name]
        # Move the light with the selected player. Each preview shows the full band.
        if on or not active:
            top = x + 76 * sin(2.1 * time + i)
            high = -2 if compact else 146
            r = 155 if trio else 212
            polygon(
                c,
                [
                    (top - 26, high),
                    (top + 26, high),
                    (x + r, center + scale * 192),
                    (x - r, center + scale * 192),
                ],
                (col & 0xFFFFFF) | 0x39_000000,
            )
        if on:
            c.save()
            c.translate(x, center - 57 * scale)
            c.scale(scale, scale)
            sparks(c, 0, 0, phase, col)
            c.restore()
        instrument(c, name, x, center, scale, time, active.note if on else None, phase)
        yy = 378 if compact else 759
        rect(c, x - 80, yy - 35, 160, 49, col if on else INK, 22)
        text(c, x, yy, name, 32, INK if on else CREAM, "title", align=0.5)
    strip(c, take, beat, phase, compact)
    if not compact:
        for j, (l, r) in enumerate(level):
            for side, amp in ((-1, l), (1, r)):
                width = 6 + float(amp) * 37
                rect(
                    c,
                    480 + side * (16 + 22 * j) - width * 0.25,
                    1021,
                    width * 0.5,
                    19,
                    MINT if side < 0 else GOLD,
                    4,
                )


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
    text(c, x + width, 56, "Python  /  Scheduling", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 150 if portrait else 181, width, a, b, 75, INK)
    text(c, x, 201 if portrait else 246, caption, 36, INK, limit=width)
    if portrait:
        editor(c, x, 746, width, 351, take, beat)
        panel(c, x, 1112, width, 214, take, beat)
    else:
        editor(c, x, 284, width, 430, take, beat)
        panel(c, x, 736, width, 249, take, beat)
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
    c.save()
    if portrait:
        rect(c, 0, 220, 1080, 507, enamel)
        c.translate(60, 220)
        c.clipRect(skia.Rect.MakeXYWH(-60, 0, 1080, 507))
    else:
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(955, 0)
        c.clipRect(skia.Rect.MakeXYWH(-5, 0, 970, 1080))
    stage(c, take, time, beat, phase, level, portrait)
    c.restore()
    fade = time - 4 * len(takes) + 0.43
    if fade > 0:
        c.drawColor((int(255 * min(1, fade / 0.41) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
