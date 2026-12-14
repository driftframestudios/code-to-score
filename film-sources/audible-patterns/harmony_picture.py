"""Two voices cross a kinetic, scale-shaped instrument. Python owns each entrance."""

from bisect import bisect_right
from inspect import getsource
from math import cos, exp, pi, sin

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
    burst,
    disc,
    heading,
    paint,
    rect,
    text,
)
from harmony import SCALES, STEPS, check, cue, enter, suggest
from hit_picture import MUTED, NIGHT, PINK, WHITE, oval

# Each caption starts on a bar. The second take restarts its own musical clock.
CHAPTERS = {
    0: (
        "The late",
        "harmony",
        "A simulated agent suggests a second part in C.",
        CREAM,
        BLUE,
    ),
    2: (
        "A match",
        "in C",
        "Version 7 matches. The musician approves bar 5.",
        MINT,
        INK,
    ),
    4: (
        "Two voices",
        "meet",
        "Bar 5 starts. The player checks the version once more.",
        GOLD,
        BLUE,
    ),
    6: (
        "A third",
        "above",
        "Count two scale steps from C to E. Listen for both notes.",
        VIOLET,
        INK,
    ),
    8: (
        "Rewind",
        "the take",
        "Replay the request. This time the musician changes key.",
        CREAM,
        BLUE,
    ),
    9: ("Move up", "to D", "The musician saves a new lead as version 8.", RED, INK),
    10: (
        "Right time,",
        "old score",
        "The original reply still points to version 7.",
        PINK,
        INK,
    ),
    12: (
        "Bar 5,",
        "lead only",
        "The player kept the edit. The old harmony stays out.",
        VIOLET,
        BLUE,
    ),
    14: (
        "How late",
        "is late?",
        "A reply must arrive before its first bar begins.",
        GOLD,
        INK,
    ),
    16: ("On the", "cutoff", "Version 8 matches. Bar 9 has already started.", RED, INK),
    18: (
        "One more",
        "chance",
        "The musician approves a new part for bar 13.",
        MINT,
        BLUE,
    ),
    20: (
        "The harmony",
        "lands",
        "D and F sharp sound together on the first beat.",
        BLUE,
        RED,
    ),
    22: (
        "Follow",
        "the notes",
        "Each lead note gets a partner two scale steps higher.",
        CREAM,
        BLUE,
    ),
    24: (
        "One score,",
        "two parts",
        "Both voices read the same position in the phrase.",
        VIOLET,
        INK,
    ),
    26: (
        "A duet",
        "in D",
        "Both parts now follow the edit to D major.",
        GOLD,
        BLUE,
    ),
}
STARTS = tuple(CHAPTERS)
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
CHECK = tuple(getsource(check).splitlines()[-5:])
ENTER = tuple(getsource(enter).splitlines()[1:])
CUE = tuple(getsource(cue).splitlines()[1:])
SUGGEST = tuple(getsource(suggest).splitlines()[-3:])


def excerpt(i, bar):
    """Each path lists only the lines followed by the example."""
    if i < 2:
        return (
            "Record a suggestion",
            (
                'original = Lead(7, "C")',
                "lead = original",
                "recorded = suggest(lead, 5)",
            ),
            (0, 1, 2),
        )
    if i in (2, 10, 11, 16, 17, 18):
        path = {"ready": (0, 2, 4), "late": (0, 2, 3), "stale": (0, 1)}[bar.status]
        arrival = {2: 3, 10: 3, 11: 3, 16: 9, 17: 9, 18: 11}[i]
        return (
            f"check(lead, reply, {arrival})",
            CHECK,
            path,
        )
    if i in (3, 19):
        return f"queued = cue(lead, reply, {bar.number}, True)", CUE, (0, 2, 4)
    if i in (4, 5, 12, 13, 20, 21):
        n = 5 if i < 20 else 13
        return (
            f"playing = enter(lead, queued, {n})",
            ENTER,
            (0, 2, 4, 6) if bar.harmony else (0, 1),
        )
    if i in (6, 7, 22, 23):
        return "suggest(lead, start)", SUGGEST, (0, 1, 2)
    if i == 8:
        return (
            "Start take B",
            ("lead = original", "queued = None", "playing = ()"),
            (0, 1, 2),
        )
    if i == 9:
        return (
            "Save a new version",
            (
                "lead = replace(lead,",
                "               rev=8,",
                '               key="D")',
            ),
            (0, 1, 2),
        )
    if i in (14, 15):
        return (
            "Predict the next reply",
            ("start = 9", "arrival = 9", "arrival >= start  # ?"),
            (0, 1, 2),
        )
    return (
        "Read both parts",
        (
            "scale = SCALES[lead.key]",
            "for i, degree in enumerate(THEME):",
            "    note = scale[degree]",
            "    other = playing[i]",
            "    print(note, other)",
        ),
        (0, 1, 2, 3, 4),
    )


def editor(c, x, y, w, h, i, bar, time):
    title, lines, path = excerpt(i, bar)
    phase = time - 2 * STARTS[bisect_right(STARTS, i) - 1]
    if i in (3, 19):
        phase = time % 2
    active = path[min(int(phase * 2.25), len(path) - 1)]
    rect(c, x, y, w, h, INK, 18)
    if lines == CHECK and phase < 0.9:
        title = (
            "reply = recorded"
            if i < 12
            else f"reply = suggest(lead, {bar.reply.start})"
        )
    text(c, x + 30, y + 52, title, 38, MINT, "mono", w - 60)
    c.drawLine(x + 26, y + 74, x + w - 26, y + 74, paint(NIGHT, 3))
    gap = min(55, (h - 96) / len(lines))
    top = y + 74 + (h - 74 - len(lines) * gap) / 2
    for j, line in enumerate(lines):
        yy = top + j * gap
        if j == active:
            rect(c, x + 12, yy, w - 24, gap, NIGHT, 7)
            rect(c, x + 12, yy, 8, gap, GOLD, 4)
        text(
            c,
            x + 34,
            yy + gap * 0.77,
            line,
            40,
            GOLD if j == active else CREAM,
            "mono",
            w - 67,
        )


def ledger(c, x, y, w, bar):
    rect(c, x + 5, y + 7, w, 204, INK, 16)
    rect(c, x, y, w, 204, WHITE, 16)
    status = bar.status
    color = RED if status in ("late", "stale") else GOLD if status == "Queued" else MINT
    text(c, x + 26, y + 52, f"Take {bar.take}   /   Bar {bar.number}", 36, INK, "title")
    rect(c, x + w - 282, y + 12, 260, 56, color, 12)
    text(c, x + w - 152, y + 52, status, 33, INK, "mono", 238, 0.5)
    c.drawLine(x + 24, y + 81, x + w - 24, y + 81, paint(MUTED, 2))
    text(
        c,
        x + 28,
        y + 130,
        f'lead.rev  {bar.lead.rev}    lead.key  "{bar.lead.key}"',
        37,
        INK,
        "mono",
        w - 54,
    )
    if bar.reply:
        line = f"reply.base  {bar.reply.base}    reply.start  {bar.reply.start}"
    else:
        line = "Waiting for the reply"
    text(c, x + 28, y + 181, line, 37, INK, "mono", w - 54)


def note_at(bar, index):
    lead, upper = bar.pitches(index)
    scale = SCALES[bar.lead.key]
    return scale.index(lead), scale.index(upper) if upper is not None else None


def top(j):
    return -10 - 18 * j


def column(c, j, note, strike, voice):
    x = (j - 3.5) * 101
    y = top(j) + strike * 14
    base = 160
    color = (RED, GOLD, VIOLET, MINT, PINK, RED, MINT, GOLD)[j]
    if voice:
        color = voice
    # A faceted resonator under each porcelain key.
    rect(c, x - 43, y, 86, base - y, INK)
    rect(c, x - 39, y, 78, base - y - 6, color)
    rect(c, x + 18, y, 20, base - y - 6, 0x44090A21)
    rect(c, x - 33, y, 8, base - y - 6, 0x66FFFFFF)
    for k in range(3):
        rect(c, x - 16, base - 99 + k * 13, 32, 6, INK, 3)
    oval(c, x, y + 5, 46, 22, INK)
    oval(c, x, y, 46, 22, WHITE)
    oval(c, x, y, 46, 22, INK, 4)
    oval(c, x, y, 34, 14, color)
    if strike > 0.06:
        oval(c, x, y, 47 + 46 * (1 - strike), 23 + 28 * (1 - strike), WHITE, 5 * strike)
    rect(c, x - 34, base - 55, 68, 46, INK, 9)
    text(c, x, base - 19, NAMES[note % 12], 34, WHITE, "title", 60, 0.5)


def marker(c, x, y, upper, time):
    c.save()
    c.translate(x, y)
    if upper:
        c.rotate(time * 72)
        burst(c, 49, INK, 10)
        burst(c, 43, GOLD, 10)
        disc(c, 0, 0, 16, INK)
        disc(c, 0, 0, 10, WHITE)
    else:
        disc(c, 0, 0, 35, INK)
        disc(c, 0, 0, 30, MINT)
        disc(c, -8, -10, 9, WHITE)
        disc(c, 0, 0, 17, INK, 4)
    c.restore()


def instrument(c, bar, next_bar, time, level):
    step = time % 2 * 4
    index = bisect_right(STEPS, step) - 1
    end = STEPS[index + 1] if index + 1 < len(STEPS) else 8
    age = step - STEPS[index]
    fraction = age / (end - STEPS[index])
    current = note_at(bar, index)
    following = (
        note_at(bar, index + 1) if index + 1 < len(STEPS) else note_at(next_bar, 0)
    )
    scale = SCALES[bar.lead.key]
    c.save()
    c.translate(0, -92)
    for j in range(4):
        disc(c, 0, 0, 126 + j * 49, 0x44FFF7D6, 2)
    if bar.harmony:
        c.save()
        for direction in (-1, 1):
            c.rotate(direction * 32)
            oval(c, 0, 0, 398, 115, 0x99FFF7DC, 3)
            angle = time * pi / 2 + direction * 1.2
            disc(c, 398 * cos(angle), 115 * sin(angle), 17, INK)
            disc(
                c,
                398 * cos(angle),
                115 * sin(angle),
                12,
                MINT if direction < 0 else GOLD,
            )
            c.rotate(-direction * 32)
        c.restore()
    c.rotate(time * 10)
    for j in range(40):
        c.rotate(9)
        amp = level[j % 20].mean()
        rect(c, -5, 212, 10, 50 + 160 * amp, 0x64FFFCE7, 5)
        disc(c, 0, 276 + 160 * amp, 5, GOLD if j % 2 else MINT)
    c.restore()
    rect(c, -428, 132, 856, 74, INK, 21)
    for j, note in enumerate(scale):
        voice = MINT if j == current[0] else GOLD if j == current[1] else None
        column(c, j, note, exp(-6 * age) if voice else 0, voice)
        rect(c, (j - 3.5) * 101 - 31, 173, 62, 12, voice or NIGHT, 6)
    # Draw a pair of trajectories. Each marker touches its labeled key at onset.
    for side, (a, b) in enumerate(zip(current, following)):
        if a is None:
            continue
        if b is None:
            b = a
        hop = 4 * fraction * (1 - fraction)
        position = a + (b - a) * fraction
        x = (position - 3.5) * 101
        y = top(position) - (43 if side else 33) - hop * (132 if side else 95)
        if 0 < age < 0.55:
            for k in range(5):
                theta = (k + 1) * pi / 6
                reach = age * 145
                disc(
                    c,
                    (a - 3.5) * 101 + cos(theta) * reach,
                    top(a) - sin(theta) * reach,
                    6 * (1 - age / 0.55),
                    GOLD if side else MINT,
                )
        # A fading arc lets the eye follow fast skips over several keys.
        for k in range(1, 8):
            f = fraction - k * 0.037
            if f <= 0:
                break
            q = a + (b - a) * f
            disc(
                c,
                (q - 3.5) * 101,
                top(q) - (43 if side else 33) - 4 * f * (1 - f) * (132 if side else 95),
                11 - k,
                0xAAFFC743 if side else 0xBB4FE5CC,
            )
        marker(c, x, y, side, time)


def stage(c, bar, next_bar, time, portrait, sleeve, level):
    x, y, w, h = (0, 235, 1080, 447) if portrait else (952, 0, 968, 1080)
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    rect(c, x, y, w, h, sleeve)
    c.translate(x + w / 2, y + h / 2)
    c.save()
    c.translate(-180 if portrait else 0, 60 if portrait else 28)
    scale = 0.745 if portrait else 1.01
    c.scale(scale, scale)
    instrument(c, bar, next_bar, time, level)
    c.restore()
    ink = INK if sleeve == RED else CREAM
    if not portrait:
        rect(c, -436, -488, 872, 79, sleeve, 14)
        text(c, -408, -434, f"{bar.lead.key} major", 49, ink, "title")
        text(c, 406, -434, "4/4   •   120 BPM", 30, ink, "mono", align=1)
    lead, upper = bar.pitches(bisect_right(STEPS, time % 2 * 4) - 1)
    for j, (label, note) in enumerate((("Lead", lead), ("Harmony", upper))):
        xx, yy, ww = (
            (177, -185 + j * 195, 333) if portrait else (-429 + j * 439, 291, 418)
        )
        rect(c, xx, yy, ww, 170, INK, 20)
        marker(c, xx + 57, yy + 85, j, time)
        text(c, xx + 119, yy + 59, label, 35, CREAM, "title")
        text(
            c,
            xx + 119,
            yy + 133,
            NAMES[note % 12] if note else "Rest",
            65,
            MINT if j == 0 else GOLD,
            "title",
            ww - 135,
        )
    c.restore()


def picture(bars, frame, portrait, level):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    i = frame // (FPS * 2)
    bar = bars[i]
    start = STARTS[bisect_right(STARTS, i) - 1]
    a, b, caption, page, sleeve = CHAPTERS[start]
    ink = CREAM if page == BLUE else INK
    c.clear(page)
    stage(c, bar, bars[min(i + 1, len(bars) - 1)], time, portrait, sleeve, level)
    x, width = (50, 980) if portrait else (55, 842)
    for j, color in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (j % 2),
            25 + 22 * (j // 2),
            20,
            20,
            color if color != page else ink,
            8 if j in (0, 3) else 2,
        )
    text(c, x + 60, 59, "Audible Patterns", 32, ink, "title")
    text(c, x + width, 59, f"Python  /  Take {bar.take}", 29, ink, "mono", align=1)
    c.drawLine(x, 82, x + width, 82, paint(ink, 2))
    heading(c, x, 161 if portrait else 185, width, a, b, 76, ink)
    text(c, x, 214 if portrait else 250, caption, 37, ink, limit=width)
    editor(
        c, x, 703 if portrait else 292, width, 385 if portrait else 431, i, bar, time
    )
    ledger(c, x, 1108 if portrait else 771, width, bar)
    if time > 55.52:
        c.drawColor(
            (int(255 * min(1, (time - 55.52) / 0.46) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
