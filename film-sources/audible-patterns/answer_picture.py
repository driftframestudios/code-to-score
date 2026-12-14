"""Who answers first? Follow the collection, then the record it releases."""

from math import cos, exp, pi, sin

import skia
from PIL import Image

from answer_music import PHRASES
from answers import Action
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
    polar,
    rect,
    text,
)

NAVY = 0xFF192340
STEEL = 0xFF8798B9
COLORS = {"A": RED, "B": MINT, "C": GOLD, "D": VIOLET, None: STEEL}
# A bar lasts two seconds. Keep each operation visible through the reply.
SCENES = (
    (
        0,
        "Who answers",
        "first?",
        "Each letter holds a whole musical phrase.",
        CREAM,
        BLUE,
    ),
    (
        2,
        "Append on",
        "the right",
        "Both collections receive A, B and C in order.",
        GOLD,
        INK,
    ),
    (3, "Predict the", "first call", "Which end does popleft() read?", INK, RED),
    (
        4,
        "First in,",
        "first out",
        "The queue takes the oldest item from the left.",
        MINT,
        BLUE,
    ),
    (7, "An empty", "queue", "An empty queue makes the if test false.", INK, MINT),
    (
        8,
        "Last in,",
        "first out",
        "The stack takes the newest item from the right.",
        VIOLET,
        INK,
    ),
    (
        11,
        "An empty",
        "stack",
        "None gives the player a rest. The beat continues.",
        INK,
        GOLD,
    ),
    (
        12,
        "Change the",
        "middle",
        "Replace B with D. Load both players again.",
        GOLD,
        BLUE,
    ),
    (13, "Two ends,", "one beat", "The queue takes A. The stack takes C.", CREAM, RED),
    (
        14,
        "They meet",
        "on D",
        "Both players reach the middle on the same beat.",
        BLUE,
        GOLD,
    ),
    (
        15,
        "Trade",
        "places",
        "Each phrase keeps its notes in the same order.",
        CREAM,
        RED,
    ),
    (16, "Start", "again", "Load A, B and C. This time D will arrive late.", INK, MINT),
    (
        17,
        "Take one",
        "from each",
        "A and C play first. Watch what stays behind.",
        CREAM,
        BLUE,
    ),
    (18, "A late", "arrival", "Append D to both. Who plays it next?", GOLD, INK),
    (
        19,
        "The stack",
        "takes D",
        "The queue plays B. C still waits ahead of D.",
        INK,
        RED,
    ),
    (20, "One more", "turn", "The queue plays C. D is next.", MINT, BLUE),
    (21, "The queue", "takes D", "The stack reaches A, its oldest item.", VIOLET, INK),
    (
        22,
        "Same arrivals,",
        "different order",
        "The late arrival played second on the stack.",
        CREAM,
        BLUE,
    ),
)


def excerpt(turn, bar, previous, history):
    if turn.action == Action.ADD:
        prefix = (
            ("from collections import deque", "queue = deque()", "stack = []")
            if bar == 0
            else ()
        )
        return (
            *prefix,
            f'queue.append("{turn.added}")',
            f'stack.append("{turn.added}")',
        )
    if turn.action == Action.LOAD:
        calls = ['calls = ["A", "B", "C"]']
        if bar == 12:
            calls.append('calls[1] = "D"')
        return (*calls, "queue = deque(calls)", "stack = list(calls)")
    if turn.action == Action.FINISH:
        return ("# In playback order", f"fifo = {history[0]}", f"lifo = {history[1]}")
    if turn.action == Action.WAIT:
        return (
            f"list(queue)  # {list(turn.queue)}",
            f"stack        # {list(turn.stack)}",
        )
    if turn.action == Action.QUEUE:
        return (
            f"list(queue)  # {list(previous.queue)}",
            "if queue:",
            "    a = queue.popleft()",
            "else:",
            "    a = None",
        )
    if turn.action == Action.STACK:
        return (
            f"stack        # {list(previous.stack)}",
            "if stack:",
            "    b = stack.pop()",
            "else:",
            "    b = None",
        )
    return (
        f"list(queue)  # {list(previous.queue)}",
        f"stack        # {list(previous.stack)}",
        f"a = queue.popleft()   # {turn.left!r}",
        f"b = stack.pop()       # {turn.right!r}",
    )


def groove(c, name, x, y, width, height, slot, ink):
    """Trace the notes in order on each spinning record's sleeve."""
    notes = PHRASES[name]
    for i, (at, pitch) in enumerate(notes):
        end = notes[i + 1][0] if i + 1 < len(notes) else 8
        h = height * (0.2 + 0.8 * (pitch - 63) / 15)
        left = x + at * width / 8
        rect(c, left, y - h, (end - at) * width / 8 - 5, h, ink, 5)
    xx = x + slot * width / 8
    c.drawLine(xx, y - height - 10, xx, y + 10, paint(CREAM, 4))


def disc_label(c, name, angle, pulse):
    color = COLORS[name]
    disc(c, 0, 0, 106, color)
    c.save()
    c.rotate(-angle * 1.4)
    for _ in range(12):
        c.rotate(30)
        rect(c, -6, -96, 12, 33 + 15 * pulse, INK, 6)
    c.restore()
    disc(c, 0, 0, 60, INK)
    if name:
        text(c, 0, 29, name, 83, color, "title", align=0.5)
    else:
        rect(c, -19, -21, 12, 42, CREAM, 3)
        rect(c, 7, -21, 12, 42, CREAM, 3)


def platter(c, name, time, phase):
    slot = phase * 8
    notes = PHRASES.get(name, ())
    pulse = max((exp(-3.8 * (slot - at)) for at, _ in notes if at <= slot), default=0)
    angle = time * 180 if name else 0
    disc(c, 0, 9, 219, INK)
    disc(c, 0, 0, 218, STEEL)
    disc(c, 0, 0, 211, INK)
    c.save()
    c.rotate(angle)
    for i in range(13):
        disc(c, 0, 0, 116 + 6 * i, 0xFF303B5B, 2)
    for i in range(72):
        c.drawLine(
            *polar(i * 5, 196),
            *polar(i * 5, 205),
            paint(CREAM if i % 3 == 0 else STEEL, 2),
        )
    for i in range(12):
        r = 118 + i * 6
        for a in (0, 180):
            c.drawArc(
                skia.Rect.MakeLTRB(-r, -r, r, r),
                a - i * 1.3,
                24,
                False,
                paint(0xFF7582A6, 2),
            )
    c.restore()
    c.save()
    zoom = 1 + 0.095 * pulse
    c.scale(zoom, zoom)
    disc_label(c, name, angle, pulse)
    c.restore()
    # Lift the arm to its rest as the last phrase clears.
    c.save()
    c.translate(219, -190)
    c.rotate(14 + phase * 8 if name else -4)
    for color, width in ((INK, 22), (CREAM, 12)):
        c.drawLine(0, 0, 0, 126, paint(color, width))
        c.drawLine(0, 122, -31, 157, paint(color, width))
    rect(c, -48, 141, 34, 43, INK, 7)
    rect(c, -43, 145, 24, 31, COLORS[name], 4)
    disc(c, 0, 0, 30, INK)
    disc(c, 0, 0, 19, STEEL)
    disc(c, 0, 0, 8, CREAM)
    c.restore()


def bridge(c, level, side, x, y):
    for i, amp in enumerate(level[:, side]):
        h = 7 + amp * 100
        rect(c, x + i * 13, y - h / 2, 8, h, CREAM, 4)


def machine(c, turn, bar, time, portrait, sleeve, level):
    x, y, w, h = (0, 255, 1080, 516) if portrait else (958, 0, 962, 1080)
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    rect(c, x, y, w, h, sleeve)
    c.translate(x + w / 2, y + h / 2)
    phase = (time / 2) % 1
    for i in range(10):
        r = 280 + i * 32 + 10 * sin(2 * pi * phase + i * 0.45)
        disc(c, 0, 0, r, INK if sleeve in (GOLD, MINT) else CREAM, 1.4)
    incoming = turn.added if bar < 3 else None
    if bar < 12:
        name = incoming or turn.left or turn.right
        color = COLORS[name]
        if portrait:
            c.translate(-239, 0)
            scale = 0.99
        else:
            c.translate(0, -129)
            scale = 1.62
        c.save()
        c.scale(scale, scale)
        entry = 1 - 0.09 * exp(-19 * phase) * cos(phase * 35)
        c.scale(entry, entry)
        platter(c, name, time, phase)
        c.restore()
        xx, yy, ww, hh = (276, -210, 454, 420) if portrait else (-360, 403, 720, 208)
        rect(c, xx + 8, yy + 9, ww, hh, INK, 22)
        rect(c, xx, yy, ww, hh, color, 22)
        label = {
            Action.ADD: "Preview",
            Action.WAIT: "Waiting",
            Action.QUEUE: "Queue",
            Action.STACK: "Stack",
        }[turn.action]
        if not name and turn.action != Action.WAIT:
            label = "Rest"
        text(c, xx + 28, yy + 56, label, 42, INK, "title")
        if name:
            text(c, xx + ww - 28, yy + 56, name, 44, INK, "mono", align=1)
            groove(c, name, xx + 30, yy + hh - 30, ww - 60, hh - 116, phase * 8, INK)
        else:
            for i in range(8):
                disc(
                    c,
                    xx + ww * (i + 0.5) / 8,
                    yy + hh * 0.65,
                    17 if i == int(phase * 8) else 6,
                    INK,
                )
    else:
        for i, name in enumerate((turn.left, turn.right)):
            c.save()
            sign = 2 * i - 1
            if portrait:
                c.translate(254 * sign, 0)
                c.scale(0.95, 0.95)
            else:
                c.translate(-145 * sign, 248 * sign)
            c.save()
            entry = 1 - 0.16 * exp(-17 * phase) * cos(phase * 32) if name else 1
            c.scale(entry, entry)
            platter(c, name, time, phase)
            c.restore()
            if not portrait:
                c.translate(385 * sign, 0)
                rect(c, -135, -163, 270, 326, INK, 18)
                text(
                    c, 0, -105, "Stack" if i else "Queue", 40, CREAM, "title", align=0.5
                )
                bridge(c, level[-16:], i, -102, -33)
                rect(c, -118, 30, 236, 109, COLORS[name], 12)
                if name:
                    groove(c, name, -104, 122, 208, 74, phase * 8, INK)
                else:
                    text(c, 0, 99, "—", 44, INK, "mono", align=0.5)
            c.restore()
        if turn.left and turn.left == turn.right:
            disc(c, 0, 0, 39, INK)
            burst(c, 36, GOLD, 8)
    c.restore()


def lane(c, x, y, w, name, row, result, side, phase, updated):
    rect(c, x, y, w, 137, NAVY, 18)
    text(c, x + 23, y + 57, name, 34, CREAM, "mono")
    text(c, x + 23, y + 101, "FIFO" if not side else "LIFO", 27, STEEL, "mono")
    first = x + 184
    for i in range(3):
        left = first + i * 112
        rect(c, left, y + 21, 98, 95, 0xFF303C5D, 12)
    for i, letter in enumerate(row):
        left = first + i * 112
        offset = 0
        if updated and i == len(row) - 1:
            offset = 23 * (1 - min(1, phase * 6)) ** 3
        elif not side and result:
            offset = 112 * (1 - min(1, max(0, phase - 0.035) * 7)) ** 3
        rect(c, left + offset, y + 21, 98, 95, COLORS[letter], 12)
        text(c, left + offset + 49, y + 87, letter, 54, INK, "title", align=0.5)
    right = x + w - 86
    c.drawLine(first + 353, y + 69, right - 85, y + 69, paint(STEEL, 4))
    for d in (-1, 1):
        c.drawLine(right - 101, y + 69 + 15 * d, right - 85, y + 69, paint(STEEL, 4))
    if result:
        # Trace the exit along the rail, above the remaining letters.
        if phase < 0.22:
            origin = first + (len(row) * 112 if side else 0) + 49
            for j in range(5):
                u = (phase - j * 0.01) / 0.17
                if 0 <= u <= 1:
                    xx = origin + (right - origin) * (1 - (1 - u) ** 2)
                    disc(c, xx, y + 11, 8 - j, COLORS[result])
        bounce = 1 + 0.14 * exp(-19 * phase) * sin(phase * 36)
        disc(c, right, y + 69, 51 * bounce, COLORS[result])
        text(c, right, y + 88, result, 55, INK, "title", align=0.5)
    else:
        text(c, right, y + 79, "—", 42, STEEL, "mono", align=0.5)


def picture(turns, frame, portrait, level):
    width, height = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(width, height)
    c = surface.getCanvas()
    time = frame / FPS
    bar = frame // (2 * FPS)
    turn = turns[bar]
    start, first, second, caption, page, sleeve = next(
        s for s in reversed(SCENES) if bar >= s[0]
    )
    ink = CREAM if page in (INK, BLUE) else INK
    c.clear(page)
    machine(c, turn, bar, time, portrait, sleeve, level)
    x, w = (52, 976) if portrait else (62, 834)
    for i, color in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (i % 2),
            33 + 22 * (i // 2),
            20,
            20,
            color if color != page else ink,
            8 if i in (0, 3) else 2,
        )
    text(c, x + 60, 67, "Audible Patterns", 32, ink, "title")
    text(c, x + w, 67, f"Python  /  {bar + 1:02} of 24", 27, ink, "mono", align=1)
    c.drawLine(x, 95, x + w, 95, paint(ink, 2))
    dx = 24 * max(0, 1 - (time - start * 2) / 0.3) ** 3
    heading(c, x + dx, 172 if portrait else 198, w - 28, first, second, 74, ink)
    text(c, x, 226 if portrait else 262, caption, 35, ink, limit=w)
    past = turns[17:bar] if turn.action == Action.FINISH else ()
    history = ([s.left for s in past if s.left], [s.right for s in past if s.right])
    lines = excerpt(turn, bar, turns[bar - 1] if bar else None, history)
    cy, ch = (784, 196) if portrait else (306, 290)
    rect(c, x, cy, w, ch, NAVY, 18)
    for j, line in enumerate(lines):
        active = (
            ("calls[1]" in line)
            or (".pop" in line and (turn.left or turn.right))
            or ("None" in line and not (turn.left or turn.right))
            or ".append" in line
        )
        color = GOLD if active else CREAM
        yy = cy + ch / 2 + 12 + (j - (len(lines) - 1) / 2) * (36 if portrait else 48)
        text(c, x + 28, yy, line, 34 if portrait else 38, color, "mono", w - 56)
    title_y = 1022 if portrait else 664
    text(c, x, title_y, "Waiting", 31, ink, "title")
    text(
        c,
        x + w,
        title_y,
        "Playing" if bar < 22 else "Last out",
        31,
        ink,
        "title",
        align=1,
    )
    for side, (name, row, result) in enumerate(
        (("queue", turn.queue, turn.left), ("stack", turn.stack, turn.right))
    ):
        if turn.action == Action.FINISH:
            result = history[side][-1]
        lane(
            c,
            x,
            (1044 if portrait else 693) + side * 149,
            w,
            name,
            row,
            result,
            side,
            1 if turn.action == Action.FINISH else (time / 2) % 1,
            turn.added,
        )
    if not portrait:
        text(c, x, 1040, "Queue  /  Stack", 26, ink, "mono")
        text(c, x + w, 1040, "4/4  •  120 BPM", 26, ink, "mono", align=1)
    if time > 47.35:
        c.drawColor(
            (int(255 * min(1, (time - 47.35) / 0.6) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
