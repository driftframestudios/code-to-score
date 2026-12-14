"""Show the two input rows, emitted pairs and the independent answering record."""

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
    disc,
    heading,
    paint,
    polar,
    polygon,
    rect,
    text,
)
from pair_music import ANSWERS
from pairing import NOTES
from revision_picture import code_size

SPAN = 5 * FPS
PINK = 0xFFFFA9BE
PLUM = 0xFF5526A0
STEEL = 0xFF324364
GREEN = 0xFF005F53
BERRY = 0xFF941F50
NIGHT = 0xFF25183E
TILES = (PINK, GOLD, MINT, VIOLET, RED)
THEME = {
    "open": (CREAM, BLUE),
    "verse": (MINT, GREEN),
    "break": (VIOLET, NIGHT),
    "build": (PINK, BERRY),
    "drop": (GOLD, BLUE),
    "bridge": (CREAM, PLUM),
    "close": (MINT, PLUM),
}
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def label(c, x, y, val, size, col=INK, kind="title", limit=None):
    text(c, x, y, val, size, col, kind, limit, align=0.5)


def editor(c, s, port, index, count, beat):
    x, w = (36, 1008) if port else (44, 870)
    for k, col in enumerate((RED, BLUE, INK, WHITE)):
        rect(c, x + k % 2 * 23, 18 + k // 2 * 23, 21, 21, col, 7)
    text(c, x + 60, 55, "Audible Patterns", 32, INK, "title")
    text(c, x + w, 54, "Python  /  zip()", 30, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 149 if port else 183, w, s.first, s.last, 78, INK)
    text(c, x, 197 if port else 247, s.hint, 37, INK, limit=w)
    y, h = (216, 332) if port else (280, 463)
    rect(c, x, y, w, h, INK, 24)
    lines = s.code.splitlines()
    step = min(82, (h - 24) / len(lines))
    size = code_size(s.code, w - 48, min(49, int(step * 0.78)))
    for i, line in enumerate(lines):
        cy = y + h / 2 + step * (i - (len(lines) - 1) / 2)
        selected = i == s.focus
        if selected:
            rect(c, x + 12, cy - step * 0.46, w - 24, step * 0.92, GOLD, 8)
        text(
            c, x + 24, cy + size * 0.33, line, size, INK if selected else WHITE, "mono"
        )
    y, h = (560, 110) if port else (765, 180)
    rect(c, x, y, w, h, INK, 24)
    limit = len(s.take.events)
    done = beat >= limit
    if done:
        state = "ValueError" if s.take.mismatch else "Stopped"
    elif s.fills and beat >= len(s.accents):
        state = "Default 1"
    else:
        state = "Playing" if beat < 4 else "Last beat"
    c.drawLine(x + w * 0.46, y + 15, x + w * 0.46, y + h - 15, paint(STEEL, 3))
    for left, key, value, color in (
        (x + 28, "Lead played", s.take.notes[: beat + 1] or "—", MINT),
        (x + w * 0.46 + 30, "Result", state, PINK if state == "ValueError" else GOLD),
    ):
        text(c, left, y + 0.35 * h, key, 30, color, "mono")
        text(c, left, y + 0.81 * h, value, 51 if not port else 43, WHITE, "mono")
    if not port:
        for n in range(count):
            rect(
                c,
                x + n * w / count,
                1000,
                w / count - 7,
                32 if n == index else 17,
                INK if n <= index else 0x4310162C,
                5,
            )


def board(c, s, beat, phase, port):
    """Inputs stay visible even if validation holds the whole phrase."""
    h = 286 if port else 414
    rect(c, 0, 0, 930, h, INK, 26)
    left = 230
    dx = 146
    centers = [left + j * dx for j in range(5)]
    top, mid, end = (52, 137, 236) if port else (77, 196, 338)
    height = 65 if port else 90
    for val, y in (("notes", top), ("accents", mid), ("play()", end)):
        text(c, 17, y + 11, val, 30, CREAM, "mono", limit=139)
    for j, (x, note, col) in enumerate(zip(centers, NOTES, TILES, strict=True)):
        active = j == beat
        available = j < len(s.accents)
        if active:
            rect(c, x - 68, 7, 136, h - 14, STEEL, 16)
        for y in (top, mid):
            rect(
                c,
                x - 56,
                y - height / 2,
                112,
                height,
                col if y == top else WHITE if available else INK,
                13,
            )
        label(c, x, top + 15, note, 46)
        if available:
            label(c, x, mid + 14, str(s.accents[j]), 42, kind="mono")
        else:
            label(c, x, mid + 10, "–", 38, PINK)
            c.drawRoundRect(
                skia.Rect.MakeXYWH(x - 56, mid - height / 2, 112, height),
                13,
                13,
                paint(PINK, 3),
            )
        if j < len(s.take.events):
            y0 = mid + height / 2
            c.drawLine(x, y0, x, end, paint(col, 5))
            if active:
                disc(c, x, y0 + min(1, phase * 4) * (end - y0), 9, WHITE)
            rect(
                c,
                x - 55,
                end - height / 2,
                110,
                height,
                col if j <= beat else STEEL,
                13,
            )
            label(
                c,
                x,
                end + 11,
                f"{note}·{s.take.events[j][1]}",
                35,
                INK if j <= beat else WHITE,
                "mono",
            )
        else:
            disc(c, x, end, 23, WHITE if active else STEEL, 5)
            c.drawLine(x - 16, end + 16, x + 16, end - 16, paint(PINK, 5))
    if len(s.accents) > 5:
        label(c, 896, mid + 12, str(s.accents[5]), 32, WHITE, "mono")
        c.drawLine(879, mid + 23, 914, mid - 23, paint(PINK, 4))


def disc_player(c, x, y, sequence, frame, offset, color, title, port):
    """The rotor advances one fifth of a turn between attacks."""
    c.save()
    c.translate(x, y)
    if port:
        c.scale(0.68, 0.68)
    elapsed = frame / FPS - offset
    current = int(elapsed) if elapsed >= 0 else -1
    phase = elapsed % 1
    playing = 0 <= current < len(sequence)
    power = exp(-phase * 6) if playing else 0
    disc(c, 0, 7, 210, INK)
    disc(c, 0, 0, 202, INK)
    disc(c, 0, 0, 196, CREAM, 4)
    for rad in (108, 122, 177, 184):
        disc(c, 0, 0, rad, STEEL, 3)
    # Hold the note under the needle, then swing its successor into place.
    t = min(1, max(0, (phase - 0.43) / 0.57))
    angle = -72 * (current + t * t * (3 - 2 * t))
    for i in range(5):
        a = angle + 72 * i
        px, py = polar(a, 146)
        active = playing and current == i
        col = color if i < len(sequence) else STEEL
        if active:
            disc(c, px, py, 48 + power * 12, WHITE, 4)
        disc(c, px, py, 39 + 6 * power * active, col)
        label(
            c,
            px,
            py + 14,
            sequence[i] if i < len(sequence) else "–",
            40,
            INK if i < len(sequence) else WHITE,
            limit=62,
        )
    c.save()
    c.rotate((1 if offset else -1) * frame * 1.2)
    for i in range(16):
        c.rotate(22.5)
        ly = -87 - 17 * power
        polygon(
            c,
            [(0, ly), (19, ly + 19), (7, -32), (-12, -45)],
            (color, GOLD, CREAM, RED)[i % 4],
        )
    c.restore()
    disc(c, 0, 0, 48, INK)
    disc(c, 0, 0, 32 + power * 8, color)
    disc(c, 0, 0, 13, INK)
    polygon(c, [(-21, -216), (21, -216), (0, -187)], GOLD)
    label(c, 0, 266, title, 43, WHITE)
    c.restore()


def picture(scenes, frame, portrait, levels):
    index, local = divmod(frame, SPAN)
    beat = local // FPS
    s = scenes[index]
    paper, wall = THEME[s.section]
    if s.take.mismatch and s.section == "close":
        paper, wall = PINK, BERRY
    surface = skia.Surface(1080, 1350) if portrait else skia.Surface(1920, 1080)
    c = surface.getCanvas()
    c.clear(paper)
    editor(c, s, portrait, index, len(scenes), beat)
    if portrait:
        rect(c, 0, 684, 1080, 666, wall)
        c.translate(75, 700)
    else:
        rect(c, 957, 0, 963, 1080, wall)
        c.translate(990, 35)
        c.scale(0.96, 0.96)
    board(c, s, beat, local % FPS / FPS, portrait)
    y = 456 if portrait else 685
    answer = tuple(NAMES[pitch % 12] for pitch in ANSWERS[s.section])
    disc_player(c, 222, y, s.take.notes, local, 0, MINT, "Lead", portrait)
    disc_player(c, 708, y, answer, local, 0.5, GOLD, "Answer", portrait)
    cols = 7 if portrait else 3
    for j in range(cols):
        for k in range(15):
            on = max(levels[-1 - j]) * 19 > k
            rect(
                c,
                465 + (j - cols // 2) * 17 - 6,
                y + 116 - k * 17,
                13,
                11,
                (RED if k > 10 else MINT) if on else INK,
                3,
            )
    left = len(scenes) * SPAN - frame
    if left < 10:
        c.drawColor((int(255 * (1 - left / 10) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
