"""Two indexed rows and two reels read the same immutable step as the score."""

from math import cos, exp, pi

import skia
from PIL import Image

from duet_picture import (
    BLUE,
    CREAM,
    FPS,
    FRAMES_PER_SLOT,
    GOLD,
    INK,
    MINT,
    RED,
    VIOLET,
    burst,
    disc,
    heading,
    paint,
    polar,
    polygon,
    rect,
    text,
)

# Start bar, heading, prediction, paper, reel background, Python excerpt.
SCENES = (
    (
        0,
        "When loops",
        "split",
        "Note 1 rings a bell. Follow it on both tracks.",
        CREAM,
        BLUE,
        (
            "from collections import deque",
            "theme = (1, 2, 3, 4, 5, 6, 7, 8)",
            "wheel = deque(theme)",
            "tape = list(theme)",
        ),
    ),
    (
        2,
        "Read by",
        "index",
        "Index 0 plays the first note in each row.",
        GOLD,
        INK,
        ("for slot in range(8):", "    a = wheel[slot]", "    b = tape[slot]"),
    ),
    (
        4,
        "Rotate a",
        "deque",
        "Each new bar moves the last note to the front.",
        INK,
        RED,
        (
            "wheel = deque(theme)",
            "for bar in range(4):",
            "    if bar:",
            "        wheel.rotate(1)",
        ),
    ),
    (
        6,
        "Same length,",
        "new order",
        "Watch note 1 move one place to the right.",
        BLUE,
        GOLD,
        ("wheel.rotate(1)", "for slot in range(8):", "    a = wheel[slot]"),
    ),
    (
        8,
        "Extend a",
        "list",
        "Start fresh. Add note 9 once, before playback.",
        MINT,
        INK,
        ("wheel = deque(theme)", "tape = list(theme)", "tape.append(9)"),
    ),
    (
        10,
        "Wrap the",
        "index",
        "The remainder cycles through 0 to 8.",
        VIOLET,
        BLUE,
        (
            "for step in range(32):",
            "    index = step % len(tape)",
            "    b = tape[index]",
        ),
    ),
    (
        12,
        "Run them",
        "together",
        "Reset both tracks. Rotate only the deque.",
        CREAM,
        BLUE,
        ("wheel = deque(theme)", "tape = list(theme)", "tape.append(9)"),
    ),
    (
        14,
        "Eight slots,",
        "nine notes",
        "The list keeps playing across bar lines.",
        INK,
        MINT,
        (
            "bar, slot = divmod(step, 8)",
            "if bar and slot == 0:",
            "    wheel.rotate(1)",
            "index = step % len(tape)",
        ),
    ),
    (
        16,
        "Listen for",
        "note 1",
        "True means both tracks play note 1.",
        BLUE,
        RED,
        ("a = wheel[slot]", "b = tape[index]", "together = a == b == 1"),
    ),
    (
        18,
        "Which one",
        "returns first?",
        "At step 63, both bells ring. Which repeats?",
        GOLD,
        INK,
        ("a = wheel[slot]", "b = tape[index]", "together = a == b == 1"),
    ),
    (
        20,
        "The deque",
        "returns",
        "The guitar rings twice at steps 63 and 64.",
        INK,
        RED,
        ("wheel.rotate(1)", "wheel[0]       # {a}", "tape[64 % 9]   # {b}"),
    ),
    (
        21,
        "The list",
        "returns",
        "The piano bell returns on the downbeat at step 72.",
        MINT,
        BLUE,
        ("72 % len(tape)   # 0", "tape[0]          # {b}", "wheel[0]         # {a}"),
    ),
    (
        22,
        "Back in",
        "step",
        "Rebuild both tracks from the original tuple.",
        CREAM,
        BLUE,
        ("wheel = deque(theme)", "tape = list(theme)", "wheel[0] == tape[0]   # True"),
    ),
)


def reel(c, row, index, angle, phase, color, second, time):
    """The highlighted sector marks the read. A moving hand shows time within it."""
    unit = 360 / len(row)
    hit = row[index] == 1
    pulse = exp(-4 * phase)
    disc(c, 0, 8, 236, INK)
    disc(c, 0, 0, 234, CREAM)
    disc(c, 0, 0, 229, INK)
    for tick in range(96):
        c.drawLine(
            *polar(tick * 3.75, 211 if tick % 4 else 207),
            *polar(tick * 3.75, 219),
            paint(CREAM, 1.6 if tick % 4 else 3),
        )
    ring = skia.Rect.MakeLTRB(-165, -165, 165, 165)
    for j, note in enumerate(row):
        theta = unit * j + angle
        active = index == j
        fill = GOLD if note == 1 else color if active else 0xFF283455
        c.drawArc(ring, theta - 90 - unit / 2 + 1, unit - 2, False, paint(fill, 69))
        x, y = polar(theta, 165)
        if active:
            disc(c, x, y, 30 + 4 * pulse, INK, 3)
            disc(c, x, y, 36 + 6 * pulse, CREAM, 2)
        text(
            c,
            x,
            y + 14,
            str(note),
            41,
            INK if active or note == 1 else CREAM,
            "mono",
            align=0.5,
        )
    for j in range(4):
        disc(c, 0, 0, 96 + j * 8, 0xFF576181, 1.3)
    c.save()
    c.rotate(time * (-60 if second else 60))
    hot = GOLD if hit else color
    if second:
        burst(c, 81 + 14 * pulse, hot, 9)
    else:
        for _ in range(8):
            c.rotate(45)
            c.drawOval(skia.Rect.MakeXYWH(-17, -83 - 12 * pulse, 34, 71), paint(hot))
    c.restore()
    disc(c, 0, 0, 42, INK)
    disc(c, 0, 0, 26, hot)
    disc(c, 0, 0, 11, INK)
    c.save()
    c.rotate(angle + (index + phase - 0.5) * unit)
    polygon(c, [(-12, -241), (12, -241), (0, -213)], color)
    c.drawLine(0, -125, 0, -93, paint(CREAM, 4))
    c.restore()


def deck(c, step, time, portrait, sleeve, rotating, meters):
    c.save()
    x, y, w, h = (0, 322, 1080, 540) if portrait else (962, 0, 958, 1080)
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    rect(c, x, y, w, h, sleeve)
    c.translate(x + w / 2, y + h / 2)
    phase = (time * 4) % 1
    # The belt closes around the drums. The moving teeth mark the common pulse.
    if not portrait:
        c.rotate(90)
        c.scale(1.06, 1.06)
    for k in range(10):
        radius = 242 + 9 * k
        belt = skia.Rect.MakeLTRB(-255 - radius, -radius, 255 + radius, radius)
        c.drawRoundRect(
            belt, radius, radius, paint(CREAM if sleeve != GOLD else INK, 1.3)
        )
    for j in range(14):
        x0 = ((j + time * 2) * 36) % 504 - 252
        for sign in (-1, 1):
            rect(
                c,
                sign * x0 - 9,
                sign * 282 - 6,
                18,
                12,
                INK if sleeve != INK else GOLD,
                3,
            )
    if not portrait:
        # Mirror the recent channel levels along the sides of the deck.
        for channel, sign in enumerate((1, -1)):
            for j, level in enumerate(meters[:, channel]):
                width = 12 + 147 * float(level)
                rect(
                    c,
                    sign * (j * 23 - 218) - 6,
                    sign * 385 - width / 2,
                    12,
                    width,
                    CREAM if sleeve != GOLD else INK,
                    6,
                )
    # Start turning just before the next bar. Settle exactly on the new note.
    turn = 0
    if step.slot == 7 and rotating:
        turn = 45 * (1 - cos(phase * pi)) / 2
    for i, (row, index, color) in enumerate(
        ((step.wheel, step.slot, RED), (step.tape, step.index, MINT))
    ):
        c.save()
        c.translate(255 if i else -255, 0)
        if not portrait:
            c.rotate(-90)
        reel(c, row, index, 0 if i else turn, phase, color, i, time)
        c.restore()
    # The thin rings grow through the gap when both bells sound.
    if step.notes == (1, 1):
        for i in range(3):
            disc(c, 0, 0, 30 + phase * 36 + i * 8, CREAM, 4 - i)
        disc(c, 0, 0, 42, INK)
        burst(c, 40 - 8 * phase, GOLD)
    else:
        disc(c, 0, 0, 17, INK)
        disc(c, 0, 0, 9, CREAM)
    c.restore()


def track(c, x, y, width, row, index, label, color):
    rect(c, x, y, width, 120, 0xFF1C2541, 18)
    text(c, x + 22, y + 47, label, 30, color, "mono")
    text(c, x + 22, y + 91, f"[{index}]", 32, CREAM, "mono")
    pitch = (width - 164) / 9
    for j, note in enumerate(row):
        xx = x + 144 + (j + 0.5) * pitch
        active = j == index
        rect(
            c,
            xx - pitch / 2 + 4,
            y + 16,
            pitch - 8,
            88,
            GOLD if note == 1 else color if active else 0xFF303D60,
            10,
        )
        if active:
            rect(c, xx - 15, y + 89, 30, 6, INK, 3)
        text(
            c,
            xx,
            y + 72,
            str(note),
            41,
            INK if active or note == 1 else CREAM,
            "mono",
            align=0.5,
        )


def picture(steps, frame, portrait, meters):
    width, height = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(width, height)
    c = surface.getCanvas()
    time = frame / FPS
    at = frame // FRAMES_PER_SLOT
    step = steps[at]
    bar = at // 8
    start, first, second, caption, page, sleeve, code = next(
        s for s in reversed(SCENES) if bar >= s[0]
    )
    ink = CREAM if page in (INK, BLUE) else INK
    c.clear(page)
    rolling = (
        at + 1 < len(steps) and steps[at + 1].wheel == step.wheel[-1:] + step.wheel[:-1]
    )
    deck(c, step, time, portrait, sleeve, rolling, meters)
    x, w = (54, 972) if portrait else (68, 826)
    for i, color in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (i % 2),
            37 + 22 * (i // 2),
            20,
            20,
            color if color != page else ink,
            8 if i in (0, 3) else 2,
        )
    text(c, x + 60, 70, "Audible Patterns", 32, ink, "title")
    text(c, x + w, 69, f"Python  /  {bar + 1:02} of 24", 26, ink, "mono", align=1)
    c.drawLine(x, 100, x + w, 100, paint(ink, 2))
    dx = 30 * max(0, 1 - (time - start * 2) / 0.38) ** 3
    heading(c, x + dx, 178 if portrait else 202, w - 32, first, second, 76, ink)
    text(c, x, 235 if portrait else 268, caption, 36, ink, limit=w)
    y = 879 if portrait else 325
    height = 191 if portrait else 274
    rect(c, x, y, w, height, 0xFF1C2541, 18)
    leading = 42 if portrait else 51
    onset = steps[bar * 8]
    for i, line in enumerate(code):
        line = line.format(a=onset.notes[0], b=onset.notes[1])
        yy = y + height / 2 + 13 + (i - (len(code) - 1) / 2) * leading
        color = RED if "wheel" in line else MINT if "tape" in line else CREAM
        if "wheel" in line and "tape" in line:
            color = GOLD
        text(c, x + 27, yy, line, 37 if portrait else 39, color, "mono", w - 54)
    status_y = 294 if portrait else 672
    text(c, x, status_y, f"step = {step.elapsed}", 33, ink, "mono")
    if 16 <= bar < 20:
        result = f"together = {step.notes == (1, 1)}"
    else:
        result = f"wheel → {step.notes[0]}    tape → {step.notes[1]}"
    text(c, x + w, status_y, result, 33, ink, "mono", align=1)
    y = 1084 if portrait else 716
    track(c, x, y, w, step.wheel, step.slot, "wheel", RED)
    track(c, x, y + 132, w, step.tape, step.index, "tape", MINT)
    if not portrait:
        text(c, x, 1039, "Guitar  /  Electric piano", 26, ink, "mono")
        text(c, x + w, 1039, "4/4  •  120 BPM", 26, ink, "mono", align=1)
    if time > 47.58:
        c.drawColor(
            (int(255 * min(1, (time - 47.58) / 0.38) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
