"""The first panel follows Python. The deck plays the snare that each hit selected."""

from dataclasses import dataclass
from inspect import getsource
from math import exp, sin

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
    rect,
    text,
)
from revision_picture import code_size
from tie_music import BEAT_MS, GAINS, LENGTH_MS, attacks
from ties import ARRIVAL, LATER, NAME, REVERSE, Take, by_arrival, by_name, play

PLUM = 0xFF592474
TEAL = 0xFF00635B
PINK = 0xFFFFA6C6
BERRY = 0xFF991A46
STEEL = 0xFF293654


@dataclass(frozen=True)
class Page:
    take: Take
    section: str
    first: str
    second: str
    hint: str
    code: str
    line: int


LOAD = """events = [(3, "switch"),
          (3, "hit"),
          (7, "hit")]"""
READ = getsource(by_name)
NUMBER = getsource(by_arrival)
PLAY = getsource(play)
POP_NAME = """order = list(by_name(events))
print(order[:2])"""
POP_NUMBER = """order = list(by_arrival(events))
print(order[:2])"""
OUTPUT = """print(play(order))"""
PAGES = (
    Page(
        NAME,
        "intro",
        "Which hit",
        "goes first?",
        "Beat 3 gets a hit and a switch. Will the hit echo?",
        LOAD,
        1,
    ),
    Page(
        NAME,
        "intro",
        "Start with a",
        "dry snare",
        "Switch turns on echo for every hit that follows.",
        PLAY,
        5,
    ),
    Page(
        NAME,
        "verse",
        "Keep each",
        "hit",
        "The list saves the sound at the moment of the hit.",
        PLAY,
        7,
    ),
    Page(
        NAME,
        "verse",
        "Build a",
        "min-heap",
        "Python puts the smallest tuple at the root.",
        "from heapq import heapify\nfrom heapq import heappop\nfrom heapq import heappush\n\nq = events.copy()\nheapify(q)\nprint(q[0])",
        5,
    ),
    Page(
        NAME,
        "turn",
        "Same beat,",
        "next field",
        "The beats tie. Python compares the strings.",
        'print((3, "hit") <\n      (3, "switch"))\nprint("hit" < "switch")',
        2,
    ),
    Page(
        NAME,
        "turn",
        "Pop the",
        "smallest",
        "Each pop removes one event from the heap.",
        READ,
        4,
    ),
    Page(
        NAME,
        "break",
        "Hit before",
        "switch",
        "The word hit sorts before switch.",
        POP_NAME,
        1,
    ),
    Page(
        NAME,
        "break",
        "Dry, then",
        "echo",
        "Beat 3 plays dry. Beat 7 plays with echo.",
        POP_NAME + "\n" + OUTPUT,
        2,
    ),
    Page(
        ARRIVAL,
        "bridge",
        "Number the",
        "arrivals",
        "The gold numbers show arrival order, starting at 0.",
        "for i, event in enumerate(events):\n    print(i, event)",
        0,
    ),
    Page(
        ARRIVAL,
        "bridge",
        "Put the number",
        "second",
        "The beat still comes first in each tuple.",
        "q = []\nfor i, (b, a) in enumerate(events):\n    heappush(q, (b, i, a))\nprint(q[0])",
        2,
    ),
    Page(
        ARRIVAL,
        "turn",
        "The numbers",
        "break the tie",
        "0 comes before 1. Python can stop comparing here.",
        'print((3, 0, "switch") <\n      (3, 1, "hit"))',
        0,
    ),
    Page(
        ARRIVAL,
        "turn",
        "Keep the",
        "beat first",
        "Push the beat, arrival number and action together.",
        NUMBER,
        3,
    ),
    Page(
        ARRIVAL,
        "chorus",
        "Switch before",
        "hit",
        "The switch now comes out first on beat 3.",
        NUMBER,
        5,
    ),
    Page(
        ARRIVAL,
        "chorus",
        "Both hits",
        "echo",
        "Python processes the switch before the hit.",
        POP_NUMBER + "\n" + OUTPUT,
        2,
    ),
    Page(
        NAME,
        "chorus",
        "Compare by",
        "name",
        "Listen to beat 3. The first snare plays once.",
        LOAD + "\n\nprint(play(by_name(events)))",
        4,
    ),
    Page(
        ARRIVAL,
        "chorus",
        "Compare by",
        "arrival",
        "Now the snare echoes on beat 3 as well.",
        LOAD + "\n\nprint(play(by_arrival(events)))",
        4,
    ),
    Page(
        REVERSE,
        "break",
        "Reverse the",
        "arrivals",
        "Queue the hit first. Which sound will it get?",
        "hit_first = [events[1],\n             events[0],\n             events[2]]\nprint(play(by_arrival(hit_first)))",
        0,
    ),
    Page(
        REVERSE,
        "break",
        "The switch",
        "waits",
        "The hit goes first on beat 3. Beat 7 still echoes.",
        "order = list(by_arrival(hit_first))\nprint(order[:2])\nprint(play(order))",
        1,
    ),
    Page(
        LATER,
        "bridge",
        "Queue beat 7",
        "first",
        "Can an earlier arrival jump ahead of beat 3?",
        "later = [events[2],\n         events[0],\n         events[1]]\nprint(later[0])",
        0,
    ),
    Page(
        LATER,
        "bridge",
        "Beat 3",
        "still wins",
        "Arrival only decides ties on the same beat.",
        "order = list(by_arrival(later))\nprint(order[0])\nprint(order[-1])",
        1,
    ),
    Page(
        NAME,
        "close",
        "One last",
        "comparison",
        "By name, hit comes first. Hear the gap.",
        LOAD + "\n\nprint(play(by_name(events)))",
        4,
    ),
    Page(
        ARRIVAL,
        "close",
        "Same beat,",
        "first in wins",
        "Switch came in first. Both hits echo.",
        LOAD + "\n\nprint(play(by_arrival(events)))",
        4,
    ),
)

COLORS = {
    "intro": (CREAM, BLUE),
    "verse": (GOLD, PLUM),
    "turn": (VIOLET, INK),
    "break": (MINT, TEAL),
    "chorus": (PINK, BERRY),
    "bridge": (CREAM, PLUM),
    "close": (GOLD, BLUE),
}
CHIPS = {(3, "hit"): PINK, (3, "switch"): MINT, (7, "hit"): GOLD}
SPAN = LENGTH_MS * FPS // 1000


def label(c, x, y, value, size, color=INK, kind="title", limit=None):
    text(c, x, y, value, size, color, kind, limit, align=0.5)


def editor(c, page, port, index, total):
    x, w = (36, 1008) if port else (44, 870)
    for j, col in enumerate((RED, BLUE, MINT, INK)):
        rect(c, x + 23 * (j % 2), 19 + 23 * (j // 2), 21, 21, col, 7)
    text(c, x + 62, 55, "Audible Patterns", 32, INK, "title")
    text(c, x + w, 54, "Python  /  heapq", 30, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 147 if port else 180, w, page.first, page.second, 78, INK)
    text(c, x, 193 if port else 245, page.hint, 37, INK, limit=w)
    y, h = (211, 365) if port else (280, 494)
    rect(c, x, y, w, h, INK, 24)
    lines = page.code.splitlines()
    step = min(79, (h - 22) / len(lines))
    size = code_size(page.code, w - 54, min(48, int(step * 0.78)))
    for i, line in enumerate(lines):
        cy = y + h / 2 + step * (i - (len(lines) - 1) / 2)
        selected = i == page.line
        if selected:
            rect(c, x + 12, cy - step * 0.48, w - 24, step * 0.96, GOLD, 8)
        text(
            c, x + 26, cy + size * 0.33, line, size, INK if selected else WHITE, "mono"
        )
    y, h = (587, 82) if port else (795, 155)
    rect(c, x, y, w, h, INK, 21)
    for i, (beat, sound) in enumerate(page.take.hits):
        left = x + 26 + i * w / 2
        if port:
            text(c, left, y + 54, f"Beat {beat}", 34, CHIPS[(beat, "hit")], "mono")
            text(c, left + 179, y + 56, sound, 46, WHITE, "title")
        else:
            text(c, left + 10, y + 52, f"Beat {beat}", 34, CHIPS[(beat, "hit")], "mono")
            text(c, left + 10, y + 124, sound, 64, WHITE, "title")
    c.drawLine(x + w / 2, y + 15, x + w / 2, y + h - 15, paint(STEEL, 3))
    if not port:
        for j in range(total):
            rect(
                c,
                x + j * w / total,
                1002,
                w / total - 7,
                32 if j == index else 16,
                INK if j <= index else 0x4710162C,
                5,
            )


def routing(c, take, frame, port):
    """Connect input positions to the order produced by repeatedly popping."""
    top, bottom = (15, 132) if port else (22, 194)
    h = 62 if port else 77
    step = 248
    start = 320
    rect(c, 0, 0, 960, top + bottom + h, INK, 26)
    for i, ev in enumerate(take.events):
        x = start + i * step
        end = start + take.order.index(ev) * step
        y = top + h - 3
        dy = bottom + 3 - y
        line = skia.Path()
        line.moveTo(x, y)
        line.cubicTo(x, y + dy * 0.5, end, y + dy * 0.5, end, y + dy)
        disc_color = CHIPS[ev]
        c.drawPath(line, paint(INK, 14))
        c.drawPath(line, paint(disc_color, 6))
        t = min(1, max(0, (frame - 4 * i) / 27))
        if 0 < t < 1:
            u = 3 * t * t - 2 * t**3
            dx = x + (end - x) * u
            cy = y + dy * (1.5 * t - 1.5 * t * t + t**3)
            disc(c, dx, cy, 14, INK)
            disc(c, dx, cy, 10, WHITE)
    for events, y, name in (
        (take.events, top, "Queued"),
        (take.order, bottom, "Popped"),
    ):
        text(c, 20, y + h / 2 + 11, name, 34, WHITE, "title", 168)
        for j, ev in enumerate(events):
            x = start + j * step
            rect(c, x - 115, y, 230, h, CHIPS[ev], 13)
            beat, action = ev
            if take.numbered:
                mid = y + h / 2
                label(c, x - 91, mid + 11, str(beat), 33, kind="mono")
                disc(c, x - 49, mid, 22, INK)
                label(c, x - 49, mid + 10, str(take.events.index(ev)), 30, GOLD, "mono")
                text(c, x - 16, mid + 11, action, 33, INK, "mono")
            else:
                label(c, x, y + h / 2 + 12, f"{beat} {action}", 36, kind="mono")
    text(
        c,
        20,
        (top + h + bottom) / 2 + 9,
        "By arrival" if take.numbered else "By name",
        27,
        GOLD,
        "mono",
    )


def wheel(c, x, angle, col, amount):
    c.save()
    c.translate(x, 0)
    disc(c, 0, 8, 183, 0x70000000)
    disc(c, 0, 0, 181, INK)
    disc(c, 0, 0, 173, CREAM, 3)
    disc(c, 0, 0, 105 + amount * 54, STEEL)
    for k in range(4):
        disc(c, 0, 0, 102 + amount * 54 - 6 * k, INK, 2)
    c.rotate(angle)
    disc(c, 0, 0, 160, col, 9)
    for j in range(6):
        c.rotate(60)
        rect(c, -18, -160, 36, 124, col, 14)
        disc(c, 0, -130, 8, INK)
        disc(c, 0, -130, 4, CREAM)
        for i in range(1, 6):
            c.rotate(10)
            disc(c, 0, -171, 2, CREAM)
        c.rotate(-50)
    disc(c, 0, 0, 76, col)
    disc(c, 0, 0, 59, CREAM)
    disc(c, 0, 0, 53, INK)
    for j in range(3):
        c.rotate(120)
        rect(c, -10, -51, 20, 23, CREAM, 8)
    disc(c, 0, 0, 19, GOLD)
    disc(c, 0, 0, 9, INK)
    c.restore()


def transport(c, take, frame, levels, progress):
    ms = frame * 1000 / FPS
    hits = tuple(attacks(take))
    pulse = max(
        (GAINS[tap] * exp(-(ms - at) / 104) for at, tap in hits if ms >= at), default=0
    )
    for x, side in ((180, -1), (780, 1)):
        c.drawLine(x + side * 155, 61, x + side * 67, 197, paint(INK, 9))
        c.drawLine(x + side * 67, 197, 480, 197, paint(INK, 9))
        disc(c, x + side * 67, 175, 28, INK)
        disc(c, x + side * 67, 175, 18, CREAM)
        disc(c, x + side * 67, 175, 9, STEEL)
    wheel(c, 180, 3900 * progress + 1000 * progress**2, MINT, 1 - progress)
    wheel(c, 780, 5900 * progress - 1000 * progress**2, GOLD, progress)
    rect(c, 368, -121, 224, 265, INK, 21)
    for j in range(12):
        height = 9 + min(1, float(max(levels[-1 - j])) * 1.6) * 62
        rect(c, 390 + 15 * j, -24 - height, 11, height, MINT if j < 9 else GOLD, 4)
    label(c, 480, 24, "Tape echo", 36, WHITE, limit=208)
    for k in range(4):
        last = max((at for at, tap in hits if ms >= at and tap == k), default=-2000)
        glow = exp(-(ms - last) / 145)
        disc(c, 408 + 48 * k, 82, 18, STEEL)
        disc(
            c,
            408 + 48 * k,
            82,
            6 + 15 * glow,
            (GOLD if k == 0 else MINT) if glow > 0.13 else INK,
        )
    rect(c, 300, 162, 360, 69, INK, 15)
    rect(c, 316, 175, 328, 41, CREAM, 8)
    for j in range(27):
        v = 0.5 + 0.5 * sin(j * 0.6 - frame * 0.3)
        size = 5 + (8 + pulse * 23) * v
        rect(c, 326 + j * 11.5, 195 - size / 2, 7, size, INK, 3)


def sequencer(c, take, frame, port):
    """The large circle is the strike. Small circles show its delayed returns."""
    h = 116 if port else 159
    rect(c, 0, 0, 960, h, INK, 22)
    beat_frame = FPS * BEAT_MS // 1000
    step = 114
    for i in range(8):
        x = 24 + i * step
        active = frame // beat_frame == i
        rect(c, x, 12, 105, h - 24, CREAM if active else STEEL, 12)
        label(
            c,
            x + 52,
            53 if port else 65,
            str(i + 1),
            38,
            INK if active else WHITE,
            "mono",
        )
    for ms, tap in attacks(take):
        at = ms * FPS / 1000
        pulse = exp(-(frame - at) / 4) if frame >= at else 0
        x = 24 + step * at / beat_frame + 17
        col = RED if tap == 0 else MINT
        r = (12 if tap == 0 else 7) + 6 * pulse
        disc(c, x, h - 36 if port else h - 47, r + 3, INK)
        disc(c, x, h - 36 if port else h - 47, r, col)
    x = 41 + step * frame / beat_frame
    rect(c, x - 4, 2, 8, h - 4, GOLD, 4)


def picture(pages, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    index, local = divmod(frame, SPAN)
    page = pages[index]
    paper, enamel = COLORS[page.section]
    if page.take.numbered and page.section in ("chorus", "close"):
        paper, enamel = MINT, BLUE
    c.clear(paper)
    editor(c, page, portrait, index, len(pages))
    if portrait:
        rect(c, 0, 682, w, 668, enamel)
        c.translate(60, 697)
    else:
        rect(c, 953, 0, 967, h, enamel)
        c.translate(980, 31)
        c.scale(0.95, 0.95)
    routing(c, page.take, local, portrait)
    c.save()
    if portrait:
        c.translate(144, 351)
        c.scale(0.7, 0.7)
    else:
        c.translate(0, 558)
    transport(c, page.take, local, levels, frame / (len(pages) * SPAN))
    c.restore()
    c.translate(0, 523 if portrait else 852)
    sequencer(c, page.take, local, portrait)
    left = len(pages) * SPAN - frame
    if left < 10:
        c.drawColor((int(255 * (1 - left / 10) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
