"""Two pendulums and a shared playhead follow the exact times in the Python lists."""

from bisect import bisect_right
from inspect import getsource
from math import cos, exp, pi

import skia
from PIL import Image

from drift import BASS, BEAT, LENGTH, STALL, USUAL, fixed, relative
from duet_picture import (
    BLUE,
    CREAM,
    FPS,
    GOLD,
    INK,
    MINT,
    RED,
    WHITE,
    disc,
    heading,
    paint,
    polar,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK
from order_picture import CORAL, PLUM, TEAL
from revision_picture import code_size

WINE = 0xFF852745
# One continuous Python session. The watch below the code holds a chosen hit
# long enough to read while the two playheads run through the phrase.
PAGES = {
    "open": (
        "Why did the drums",
        "drift?",
        "Two bars. Four beats each. The bass hits every 625 ms.",
        f"BEAT = {BEAT}\nbass = [i * BEAT\n        for i in range(8)]\nprint(bass[-1])",
        0,
        8,
        CREAM,
        BLUE,
    ),
    "work": (
        "Add",
        "25 ms of work",
        "Simulate 25 ms of work, then wait a full beat.",
        f"work = {USUAL[0]}\ncosts = [work] * 7\nprint(work + BEAT)",
        2,
        2,
        GOLD,
        PLUM,
    ),
    "loop": (
        "Wait after",
        "each hit",
        "Each wait starts after the work finishes.",
        getsource(relative),
        4,
        3,
        PINK,
        WINE,
    ),
    "early": (
        "The gap",
        "grows",
        "Every trip through the loop adds another 25 ms.",
        "drums = relative(costs)\nprint(bass[:3])\nprint(drums[:3])",
        0,
        3,
        CREAM,
        TEAL,
    ),
    "gap": (
        "Seven waits",
        "later",
        "The eighth hit lands 175 ms behind the bass.",
        "late = drums[-1] - bass[-1]\nprint(late)\nprint(7 * work)",
        0,
        8,
        MINT,
        BLUE,
    ),
    "origin": (
        "Count from",
        "the start",
        "Give each hit a target on the bass clock.",
        "i = 7\ndue = i * BEAT\nprint(due)",
        1,
        8,
        CREAM,
        PLUM,
    ),
    "fixed": (
        "Use fixed",
        "deadlines",
        "If the hit is ready early, wait until it’s due.",
        getsource(fixed),
        5,
        2,
        GOLD,
        TEAL,
    ),
    "wait": (
        "Wait only",
        "what’s left",
        "After 25 ms of work, wait 600 ms for beat two.",
        "drums = fixed(costs)\nready = drums[0] + work\nwait = drums[1] - ready\nprint(wait)",
        2,
        2,
        CREAM,
        BLUE,
    ),
    "before": (
        "Full wait,",
        "every time",
        "Follow the drums as the two hands pull apart.",
        "drums = relative(costs)\nprint(drums[-1])",
        0,
        8,
        PINK,
        WINE,
    ),
    "after": (
        "Same work,",
        "steady beat",
        "The targets stay fixed across both bars.",
        "drums = fixed(costs)\nprint(drums[-1])",
        0,
        8,
        MINT,
        TEAL,
    ),
    "stall": (
        "One job",
        "runs long",
        "Preparing hit four now takes 800 ms.",
        f"slow = costs.copy()\nslow[2] = {STALL[2]}\ndrums = fixed(slow)",
        1,
        4,
        CREAM,
        PLUM,
    ),
    "four": (
        "Too late for",
        "beat four",
        "The hit is ready at 2050 ms. Play it then.",
        "due = 3 * BEAT\nready = drums[2] + slow[2]\nprint(max(due, ready))",
        2,
        4,
        GOLD,
        WINE,
    ),
    "five": (
        "Can beat five",
        "catch up?",
        "The next hit is ready with 425 ms to spare.",
        "due = 4 * BEAT\nready = drums[3] + slow[3]\nprint(due - ready)",
        2,
        5,
        MINT,
        BLUE,
    ),
    "compare": (
        "One late hit,",
        "then back",
        "Only the fourth hit missed its target.",
        "gaps = [d - b for d, b\n        in zip(drums, bass)]\nprint(gaps[3:5])",
        2,
        4,
        CREAM,
        TEAL,
    ),
    "return": (
        "Roll back",
        "the clock",
        "Try the seven short jobs with full waits again.",
        "drums = relative(costs)\nprint(drums[-1] - bass[-1])",
        0,
        8,
        PINK,
        PLUM,
    ),
    "land": (
        "Back on",
        "the beat",
        "Each deadline starts from the same origin.",
        "drums = fixed(costs)\nprint(drums == bass)",
        0,
        8,
        GOLD,
        BLUE,
    ),
}


def panel(c, scene, i, count, port):
    title, accent, hint, source, focus, hit, paper, enamel = PAGES[scene.name]
    c.clear(paper)
    x, w = (38, 1004) if port else (47, 862)
    for j, col in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (j % 2),
            21 + 22 * (j // 2),
            20,
            20,
            col if paper != col else INK,
            7,
        )
    text(c, x + 57, 56, "Audible Patterns", 32, INK, "title")
    text(c, x + w, 56, "Python  /  Scheduling", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 150 if port else 178, w, title, accent, 77, INK)
    text(c, x, 199 if port else 244, hint, 37, INK, limit=w)
    y, h = (220, 342) if port else (278, 443)
    rect(c, x, y, w, h, INK, 25)
    lines = source.splitlines()
    step = min(80, (h - 30) / len(lines))
    size = code_size(source, w - 48, min(48, int(step * 0.78)))
    for j, line in enumerate(lines):
        cy = y + h / 2 + step * (j - (len(lines) - 1) / 2)
        if j == focus:
            rect(c, x + 12, cy - step * 0.47, w - 24, step * 0.94, GOLD, 9)
        text(
            c,
            x + 24,
            cy + size * 0.33,
            line,
            size,
            INK if j == focus else WHITE,
            "mono",
        )
    y, h = (576, 128) if port else (742, 211)
    rect(c, x, y, w, h, INK, 23)
    goal = BASS[hit - 1]
    played = scene.hits[hit - 1]
    cells = (
        ("Hit", str(hit), WHITE),
        ("Bass", f"{goal} ms", MINT),
        ("Drums", f"{played} ms", PINK),
        ("Late", f"{played - goal} ms", GOLD),
    )
    for k, (label, value, color) in enumerate(cells):
        left = x + w * (0.03, 0.162, 0.47, 0.78)[k]
        text(c, left, y + 0.34 * h, label, 32, color, "mono")
        text(c, left, y + 0.79 * h, value, 45 if port else 39, WHITE, "mono")
    if not port:
        for n in range(count):
            rect(
                c,
                x + n * w / count,
                1000,
                w / count - 7,
                32 if n == i else 15,
                INK if i >= n else 0x4510162C,
                5,
            )
    return enamel


def pendulum(c, x, times, now, color, label, levels):
    """Interpolate the hand between successive attacks; each endpoint is a hit."""
    i = bisect_right(times, now) - 1
    until = times[i + 1] if i + 1 < len(times) else LENGTH
    phase = (now - times[i]) / (until - times[i])
    angle = -59 * cos(pi * (i + phase))
    pulse = exp(-(now - times[i]) / 90)
    c.save()
    c.translate(x, 252)
    disc(c, 0, -52, 192, INK)
    disc(c, 0, -52, 187, CREAM, 4)
    for j in range(25):
        c.save()
        c.rotate(-62 + j * 124 / 24)
        length = 21 + float(max(levels[j % 20])) * 62
        rect(c, -5, -200, 10, length, (MINT, GOLD, CORAL, PINK)[min(3, j // 6)], 5)
        c.restore()
    for a in (-59, 59):
        dx, dy = polar(a, 160)
        disc(c, dx, dy, 20, color, 4)
    for r in (72, 103, 132):
        c.drawArc(skia.Rect.MakeLTRB(-r, -r, r, r), -150, 120, False, paint(NIGHT, 5))
    for k in range(8, 0, -1):
        trail = -59 * cos(pi * (i + max(0, phase - k * 0.032)))
        x, y = polar(trail, 160)
        disc(c, x, y, 18 - k * 1.4, (color & 0xFFFFFF) | ((156 - k * 15) << 24))
    c.save()
    c.rotate(angle)
    rect(c, -8, -179, 16, 200, WHITE, 7)
    disc(c, 0, -160, 24 + pulse * 10, GOLD)
    disc(c, 0, -160, 10, INK)
    c.restore()
    c.save()
    c.rotate(now * 0.036)
    for n in range(12):
        c.rotate(30)
        rect(c, -10, 0, 20, 63 + 9 * pulse, (color, CREAM, GOLD)[n % 3], 10)
    c.restore()
    disc(c, 0, 0, 37, INK)
    text(c, 0, 14, str(i + 1), 40, WHITE, "mono", align=0.5)
    rect(c, -105, 96, 210, 61, color, 27)
    text(c, 0, 140, label, 39, INK, "title", align=0.5)
    c.restore()


def timeline(c, scene, now):
    rect(c, 0, 0, 910, 274, INK, 24)
    start = 159
    scale = 724 / LENGTH

    def pos(ms):
        return start + ms * scale

    for i, goal in enumerate(BASS):
        x = pos(goal)
        watched = PAGES[scene.name][5] == i + 1
        if watched:
            rect(c, x - 23, 7, 46, 48, GOLD, 11)
        text(c, x, 42, str(i + 1), 31, INK if watched else CREAM, "mono", align=0.5)
        for j in range(3):
            tick = pos(goal + j * BEAT / 3)
            c.drawLine(tick, 66, tick, 247, paint(MUTED if j == 0 else NIGHT, 2))
        c.drawLine(
            x,
            105,
            pos(scene.hits[i]),
            211,
            paint(GOLD if scene.hits[i] != goal else WHITE, 6),
        )
    cursor = pos(now)
    c.drawLine(cursor, 62, cursor, 253, paint(WHITE, 4))
    for y, label, times, hue in (
        (105, "Bass", BASS, MINT),
        (211, "Drums", scene.hits, PINK),
    ):
        text(c, 19, y + 11, label, 32, hue, "title", 115)
        for onset in times:
            x = pos(onset)
            power = exp(-(now - onset) / 120) if now >= onset else 0
            r = 18 + 14 * power
            if label == "Bass":
                disc(c, x, y, r, hue)
            else:
                rect(c, x - r, y - r, 2 * r, 2 * r, hue, 7)
            disc(c, x, y, 7, INK)


def picture(scenes, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    i, now = divmod(frame * 1000 // FPS, LENGTH)
    # Count subdivisions before rounding to milliseconds.
    eighth = frame * 3000 // (FPS * BEAT)
    s = scenes[i]
    enamel = panel(c, s, i, len(scenes), portrait)
    if portrait:
        rect(c, 0, 718, w, 632, enamel)
        c.save()
        c.translate(171, 724)
        c.scale(0.81, 0.81)
    else:
        rect(c, 957, 0, 963, h, enamel)
        c.save()
        c.translate(983, 114)

    distance = 70 if portrait else 0
    pendulum(c, 222 - distance, BASS, now, MINT, "Bass", levels)
    pendulum(c, 688 + distance, s.hits, now, PINK, "Drums", levels)
    c.restore()
    if portrait:
        text(c, 540, 852, "12/8", 48, WHITE, "title", align=0.5)
        text(c, 540, 911, f"Bar {now // (4 * BEAT) + 1}", 39, WHITE, "mono", align=0.5)
        for j in range(3):
            active = eighth % 3 == j
            disc(c, 497 + j * 43, 956, 15 if active else 10, GOLD if active else INK)
        c.translate(99, 1066)
        c.scale(0.97, 0.97)
    else:
        text(c, 1005, 76, "12/8 shuffle", 43, WHITE, "title")
        text(c, 1862, 76, "96 BPM", 38, WHITE, "mono", align=1)
        text(c, 1007, 626, f"Bar {now // (4 * BEAT) + 1}", 39, WHITE, "mono")
        for j in range(4):
            x = 1166 + 178 * j
            rect(c, x, 576, 162, 72, INK, 17)
            for k in range(3):
                active = eighth % 12 == j * 3 + k
                px = x + 34 + k * 47
                if k == 0:
                    rect(c, px - 15, 597, 30, 30, GOLD if active else MINT, 6)
                else:
                    disc(c, px, 612, 16 if active else 10, GOLD if active else MUTED)
        c.translate(983, 690)
    timeline(c, s, now)
    left = len(scenes) * LENGTH - frame * 1000 // FPS
    if left < 170:
        c.drawColor((int(255 * (1 - left / 170) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
