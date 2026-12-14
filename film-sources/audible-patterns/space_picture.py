"""One space left. The code, tape transport and answer strip share one trace."""

from math import exp, pi, sin

import skia
from PIL import Image

from answer_music import PHRASES
from duet_picture import (
    BLUE,
    CREAM,
    FPS,
    GOLD,
    INK,
    MINT,
    RED,
    VIOLET,
    disc,
    heading,
    paint,
    polygon,
    rect,
    text,
)
from space import Policy

PANEL = 0xFF1C2642
SLATE = 0xFF364462
SMOKE = 0xFFA5B7CF
COLOR = {"A": RED, "B": MINT, "C": GOLD, None: SMOKE}
# A new take begins every five bars after the four-bar audition.
PALETTE = ((CREAM, BLUE), (MINT, INK), (GOLD, BLUE), (VIOLET, INK), (BLUE, RED))
INTRO = (
    ("One space", "left", "A takes the first slot. Hear the notes rise."),
    ("Both slots", "full", "B takes the last slot. Its notes fall."),
    ("Here comes", "C", "C repeats a note. Where can it go?"),
    ("Three calls,", "two slots", "Which phrases will the player get?"),
)


def script(bar, turn):
    """Show the producer and consumer in separate excerpts."""
    a, b, c = turn.calls
    setup = (
        "import asyncio",
        "q = asyncio.Queue(maxsize=2)",
        f'q.put_nowait("{a}")',
        f'q.put_nowait("{b}")',
    )
    if bar < 4:
        lines = setup[:3] if bar == 0 else setup
        if bar >= 2:
            lines += ("q.full()  # True",)
        return (*INTRO[bar], lines, len(lines) - 1)
    step = (bar - 4) % 5
    if turn.policy is Policy.EVICT:
        setup = (
            "from collections import deque",
            f'q = deque(["{a}", "{b}"],',
            "          maxlen=2)",
        )
        if step == 0:
            if bar == 19:
                return (
                    "Your",
                    "turn",
                    "B and C fill the deque. A arrives next.",
                    setup,
                    1,
                )
            return (
                "Keep the",
                "latest two",
                "A bounded deque starts with A and B.",
                setup,
                2,
            )
        if step == 1:
            title = (
                ("Which plays", "first?") if bar == 20 else ("A leaves", "on the left")
            )
            return (
                *title,
                f"Appending {c} on the right evicts the oldest item.",
                (*setup, f'q.append("{c}")'),
                3,
            )
    elif turn.policy is Policy.WAIT:
        if step == 0:
            return (
                "Wait for",
                "room",
                "The producer and player run as separate tasks.",
                setup,
                1,
            )
        if step == 1:
            return (
                "C waits",
                "outside",
                "The full queue pauses the producer at await.",
                (
                    "async def produce():",
                    '    await q.put("C")',
                    "",
                    "task = asyncio.create_task(produce())",
                    "await asyncio.sleep(0)",
                ),
                1,
            )
    else:
        if step == 0:
            return (
                "Start",
                "again",
                "Same two slots. This producer tries once.",
                setup,
                1,
            )
        if step == 1:
            return (
                "Drop the",
                "new call",
                "Python raises QueueFull. Our handler drops C.",
                (
                    "try:",
                    '    q.put_nowait("C")',
                    "except asyncio.QueueFull:",
                    '    dropped = "C"',
                ),
                3,
            )

    if bar == 6:
        lines = ("note = q.get_nowait()", "await task")
    elif turn.policy is Policy.EVICT:
        lines = ("if q:", "    note = q.popleft()", "else:", "    note = None")
    else:
        lines = (
            "if not q.empty():",
            "    note = q.get_nowait()",
            "else:",
            "    note = None",
        )
    if turn.play is None:
        if bar == 23:
            return (
                "C, A,",
                "then a rest",
                "A pushed B out. C was next in line.",
                lines,
                3,
            )
        return (
            "A bar",
            "of rest",
            (
                "C stayed out. The player finds an empty queue."
                if bar == 13
                else "A left early. B and C have both played."
            ),
            lines,
            3,
        )
    caption = {
        6: "A leaves. The producer can now put C behind B.",
        7: "B plays next. C moves to the front.",
        8: "The producer waited. All three phrases played.",
        11: "A still plays first. B is the only phrase left.",
        12: "B plays second. What will the next read find?",
        16: "B became the oldest item when A left.",
        17: "C plays second. Which phrase did we lose?",
        21: "C was at the front after A pushed B out.",
        22: "A plays second. The deque is now empty.",
    }[bar]
    return f"Play {turn.play}", ("first", "next", "last")[step - 2], caption, lines, 1


def reel(c, x, y, radius, angle):
    disc(c, x, y, radius, INK)
    for i in range(4):
        disc(c, x, y, radius - 4 * i, SLATE, 1.8)
    disc(c, x, y, 40, CREAM)
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    for _ in range(6):
        c.rotate(60)
        rect(c, -5, -35, 10, 14, INK, 3)
    disc(c, 0, 0, 14, INK)
    disc(c, 0, 0, 7, SMOKE)
    c.restore()


def cassette(c, name, time, pulse, spinning):
    """Local coordinates put the spindle line through the origin."""
    color = COLOR[name]
    rect(c, -339, -189, 684, 414, INK, 30)
    rect(c, -343, -207, 686, 414, INK, 27)
    rect(c, -336, -200, 672, 400, color, 22)
    rect(c, -310, -173, 620, 259, CREAM, 19)
    rect(c, -304, -167, 608, 247, INK, 15)
    for x in (-318, 318):
        for y in (-182, 182):
            disc(c, x, y, 8, INK)
            c.drawLine(x - 4, y - 4, x + 4, y + 4, paint(CREAM, 2))
    text(c, -270, -82, name or "–", 93, color, "title")
    if name:
        # The printed score uses the same note positions as the synthesizer.
        notes = PHRASES[name]
        for j, (step, note) in enumerate(notes):
            end = notes[j + 1][0] if j + 1 < len(notes) else 8
            x = -167 + step * 54
            y = -113 - (note - 66) * 3.7
            active = spinning and step <= time % 2 * 4 < end
            rect(
                c,
                x,
                y,
                (end - step) * 54 - 8,
                17 + 8 * active,
                CREAM if active else color,
                7,
            )
    else:
        for j in range(8):
            rect(c, -166 + j * 54, -125, 42, 6, SLATE, 3)
    rect(c, -260, -62, 520, 124, SLATE, 62)
    rect(c, -104, -35, 208, 70, CREAM, 8)
    speed = time * 190 if spinning else 0
    for i in range(10):
        x = -97 + 21 * i
        rect(c, x, -20, 4, 40 if i % 3 == 0 else 21, INK, 2)
    for sign in (-1, 1):
        reel(
            c,
            sign * 166,
            0,
            71 + sign * 10 * sin(time * pi / 4) if spinning else 75,
            speed + sign * 14,
        )
    polygon(c, [(-245, 199), (-211, 111), (211, 111), (245, 199)], INK)
    for x in (-167, -92, 92, 167):
        disc(c, x, 163, 16 if abs(x) > 100 else 11, CREAM)
    rect(c, -50, 145, 100, 35, SLATE, 6)
    for i in range(6):
        rect(c, -41 + i * 15, 151, 8, 22, MINT if pulse > i / 7 else INK, 2)
    for sign in (-1, 1):
        for i in range(10):
            rect(c, sign * 277 - 28, 101 + i * 7, 56, 3, INK)


def deck(c, x, y, w, h, name, state, sleeve, time, level, portrait):
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    rect(c, x, y, w, h, sleeve)
    c.translate(x + w / 2, y + h / 2)
    phase = time % 2
    pulse = exp(-8 * (time % 0.5))
    running = state in ("Playing", "Preview")
    cx, cy = (-174, -5) if portrait else (0, -68)
    c.save()
    c.translate(cx, cy)
    c.rotate(time * 8)
    # The two interleaved sets of rays run at different speeds.
    for k in range(36):
        c.rotate(10)
        rect(c, -3, 174, 6, 750, 0x2CFFF5C9, 3)
        rect(c, -11, 278, 22, 96 + pulse * 40, 0x49FFF5C9, 11)
    c.rotate(-time * 18)
    for k in range(12):
        c.rotate(30)
        disc(c, 0, 393 + 12 * pulse, 8, GOLD if k % 2 else MINT)
    c.restore()
    ink = INK if sleeve == RED else CREAM
    if not portrait:
        text(c, -385, -417, state, 50, ink, "title")
        text(c, 385, -417, "Two slots", 30, ink, "mono", align=1)
        c.drawLine(-385, -385, 385, -385, paint(ink, 3))
    c.save()
    bounce = exp(-9 * phase) * sin(phase * 20)
    # A tape flips into place at an admission decision. The rejected tape tips out.
    flip = max(0, 1 - phase / 0.34) ** 3
    if state in ("Evicted", "Dropped"):
        flip = min(1, max(0, (phase - 1.56) / 0.44)) ** 3
    tilt = 2 * sin(time * pi / 2) + 3 * bounce
    c.translate(cx, cy + 5 * sin(time * pi) - 10 * bounce)
    c.rotate(tilt + flip * 8)
    zoom = (0.835 if portrait else 1.08) * (1 + 0.026 * pulse + 0.05 * bounce)
    c.scale(zoom * (1 - 0.35 * flip), zoom * (1 - 0.86 * flip))
    cassette(c, name, time, pulse, running)
    c.restore()
    # Meter the finished mix. The beat continues through an empty read.
    if portrait:
        rect(c, 182, -188, 326, 376, INK, 22)
        text(c, 345, -123, state, 38, CREAM, "title", 278, 0.5)
        mx, my, mw, mh = 207, 35, 280, 120
    else:
        rect(c, -393, 264, 786, 196, INK, 22)
        mx, my, mw, mh = -360, 384, 720, 99
    for i, (a, b) in enumerate(level):
        length = max(7, min(mh, (a + b) * 0.72 * mh))
        rect(
            c,
            mx + i * mw / 20,
            my - length,
            mw / 20 * 0.72,
            length,
            COLOR[name] if i >= 14 else MINT,
            4,
        )
    for i in range(8):
        rect(
            c,
            mx + i * mw / 8,
            my + 19,
            mw / 8 - 7,
            22,
            GOLD if i == int(phase * 4) else SLATE,
            4,
        )
    if portrait:
        text(c, 345, 144, "120 BPM", 31, CREAM, "mono", align=0.5)
    c.restore()


def chip(c, x, y, label, color, size):
    rect(c, x, y, size, size, color, 14)
    text(
        c,
        x + size / 2,
        y + size * 0.72,
        label,
        size * 0.62,
        INK,
        "title",
        size * 0.83,
        0.5,
    )


def display(turn, bar):
    if bar == 20:
        return "Predict", None
    if bar < 3:
        return "Preview", turn.play
    if turn.waiting:
        return "Waiting", turn.waiting
    if turn.dropped:
        return ("Evicted" if turn.policy is Policy.EVICT else "Dropped"), turn.dropped
    if bar == 3 or (bar - 4) % 5 == 0:
        return "Incoming", turn.calls[2]
    return ("Playing", turn.play) if turn.play else ("Rest", None)


def transport(c, x, y, w, turns, bar, time, ink):
    turn = turns[bar]
    index = (bar - 4) % 5
    rect(c, x, y, w, 158, PANEL, 19)
    text(
        c,
        x + 28,
        y + 51,
        "Queue" if turn.policy != Policy.EVICT else "Deque",
        35,
        CREAM,
        "title",
    )
    text(c, x + 28, y + 109, f"{len(turn.slots)} / 2", 32, MINT, "mono")
    # Hold both sockets still while the surviving item slides to the front.
    for j in range(2):
        xx = x + 179 + 126 * j
        rect(c, xx, y + 25, 108, 108, SLATE, 14)
        text(c, xx + 54, y + 92, "·", 42, SMOKE, "mono", align=0.5)
    move = bar >= 4 and (index >= 2 or (index == 1 and turn.policy == Policy.EVICT))
    slots = ("?", "?") if bar == 20 else turn.slots
    for j, note in enumerate(slots):
        shift = max(0, 1 - (time % 2) * 3) ** 3 if move and bar != 20 else 0
        glide = 126 * shift if j == 0 else 0
        size = 108 if j == 0 else 108 * (1 - shift)
        if size > 8:
            chip(
                c,
                x + 179 + 126 * j + glide + 108 - size,
                y + 79 - size / 2,
                note,
                COLOR.get(note, SMOKE),
                size,
            )
    c.drawLine(x + 445, y + 22, x + 445, y + 136, paint(SLATE, 3))
    title, note = display(turn, bar)
    text(c, x + 475, y + 91, title, 34, CREAM, "title", w - 638)
    chip(c, x + w - 134, y + 25, note or ("?" if bar == 20 else "–"), COLOR[note], 108)
    yy = y + 232
    text(c, x, yy, "Playback", 35, ink, "title")
    answers = turns[bar - index + 2 : bar + 1] if bar >= 4 and index >= 2 else ()
    for i in range(3):
        xx = x + 200 + i * (w - 200) / 3
        width = (w - 200) / 3 - 10
        rect(c, xx, yy - 47, width, 72, INK, 15)
        if i < len(answers):
            played = answers[i].play
            rect(c, xx + 4, yy - 43, width - 8, 64, COLOR[played], 11)
            text(
                c, xx + width / 2, yy + 4, played or "Rest", 38, INK, "title", align=0.5
            )
        else:
            text(c, xx + width / 2, yy + 4, "?", 34, SMOKE, "mono", align=0.5)


def picture(turns, frame, portrait, level):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    bar = frame // (2 * FPS)
    turn = turns[bar]
    take = 0 if bar < 4 else 1 + (bar - 4) // 5
    page, sleeve = PALETTE[take]
    ink = CREAM if page == BLUE else INK
    c.clear(page)
    x, width = (50, 980) if portrait else (58, 842)
    state, name = display(turn, bar)
    deck(
        c,
        *((0, 237, 1080, 450) if portrait else (958, 0, 962, 1080)),
        name,
        state,
        sleeve,
        time,
        level,
        portrait,
    )
    for i, color in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (i % 2),
            28 + 22 * (i // 2),
            20,
            20,
            color if color != page else ink,
            8 if i in (0, 3) else 2,
        )
    text(c, x + 60, 62, "Audible Patterns", 32, ink, "title")
    text(
        c,
        x + width,
        62,
        f"Python  /  {bar + 1:02} of {len(turns)}",
        28,
        ink,
        "mono",
        align=1,
    )
    c.drawLine(x, 87, x + width, 87, paint(ink, 2))
    a, b, caption, lines, active = script(bar, turn)
    heading(c, x, 163 if portrait else 192, width, a, b, 77, ink)
    text(c, x, 216 if portrait else 259, caption, 37, ink, limit=width)
    top, box = (712, 299) if portrait else (310, 338)
    rect(c, x, top, width, box, INK, 19)
    dy = 47 if portrait else 53
    y = top + box / 2 + 13 - (len(lines) - 1) * dy / 2
    rect(c, x + 12, y + active * dy - 37, width - 24, dy, PANEL, 9)
    rect(c, x + 12, y + active * dy - 37, 7, dy, GOLD, 3)
    for j, line in enumerate(lines):
        text(
            c,
            x + 37,
            y + j * dy,
            line,
            42 if portrait else 41,
            GOLD if j == active else CREAM,
            "mono",
            width - 68,
        )
    transport(c, x, 1035 if portrait else 695, width, turns, bar, time, ink)
    if not portrait:
        text(c, x, 1033, "Two slots   /   Three calls", 27, ink, "mono")
        text(c, x + width, 1033, "4/4   •   120 BPM", 27, ink, "mono", align=1)
    if time > 47.5:
        c.drawColor(
            (int(255 * min(1, (time - 47.5) / 0.46) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
