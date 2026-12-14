"""Gold identifies the hits scheduled by the highlighted Python in this bar."""

from inspect import getsource
from math import exp

import skia
from PIL import Image

from breakbeat import BAR, PARTS, SCORE, hits, roll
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
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK
from order_picture import PAGES, editor, rack, values

COLORS = (MINT, PINK, CREAM)
# The timing functions and trace are shared with the melodic edition.
PROMPTS = {
    "raw": ("Does the order", "matter?", "The snare starts 460 ms into each bar."),
    "snap": ("Snap the", "snare", "Round the hit to the nearest 250 ms mark."),
    "delay": ("Push it", "back", "Start at 460 ms again. Add 100 ms."),
    "first": ("Snap,", "then delay", "The snare lands just after beat two."),
    "reverse": ("Delay,", "then snap", "The snare now lands on beat two."),
    "compare": ("100 ms", "earlier", "Subtract the first result from the second."),
    "pipeline": (
        "Pass in",
        "the functions",
        "Each return value sets up the next call.",
    ),
    "forward": ("Move the", "kick", "The extra kick follows the snare."),
    "back": ("Stack the", "hits", "The kick and snare now hit together."),
    "edge": (
        "Try the",
        "hi-hat",
        "Start at 560 ms. Will the swap still move it earlier?",
    ),
    "half": ("Find the", "midpoint", "A tie at 625 rounds up to 750."),
    "second": (
        "Snap the",
        "first hat",
        "The next two hits follow at 100 ms intervals.",
    ),
    "cross": ("Delay the", "first hat", "660 rounds to 750. The whole fill shifts."),
    "difference": ("150 ms", "later", "Same swap, opposite direction."),
    "return": ("Build a", "snare roll", "Delay each hit to get the next one."),
    "finish": ("Move all", "four hits", "Swap the calls that set the first hit."),
}


def roll_code(scene):
    if scene.name == "return":
        return (*getsource(roll).splitlines(), "print(roll(delay(snap(460))))")
    return ("start = 460", "ms = snap(delay(start))", "print(roll(ms))")


def roll_panel(c, x, y, w, h, scene):
    rect(c, x, y, w, h, INK, 24)
    lines = roll_code(scene)
    gap = min(62, (h - 44) / len(lines))
    for i, line in enumerate(lines):
        hot = i == (3 if scene.name == "return" else 1)
        cy = y + h / 2 + gap * (i - (len(lines) - 1) / 2)
        if hot:
            rect(c, x + 14, cy - gap / 2, w - 28, gap - 2, GOLD, 9)
        text(c, x + 30, cy + 12, line, 39, INK if hot else WHITE, "mono", w - 60)


def drums(c, events, now, part, time):
    for j, name in enumerate(PARTS):
        c.save()
        c.translate(160 + 310 * j, 168)
        last = max(
            (e.ms for e in events if e.part == name and e.ms <= now), default=-2000
        )
        punch = exp(-(now - last) / 96)
        color = COLORS[j]
        disc(c, 0, 9, 125, INK)
        disc(c, 0, 0, 125, GOLD if name == part else WHITE)
        disc(c, 0, 0, 116, INK)
        c.save()
        c.rotate(time * (17 + 6 * j))
        for i in range(20):
            c.rotate(18)
            rect(c, -5, 83, 10, 13 + 15 * punch if i % 2 else 22 + 8 * punch, color, 5)
        scale = 1 + 0.13 * punch
        c.scale(scale, scale)
        if j == 0:
            disc(c, 0, 0, 70, color)
            disc(c, 0, 0, 49, INK, 6)
            disc(c, 0, 0, 24, GOLD)
        elif j == 1:
            burst(c, 77, color, 14)
            disc(c, 0, 0, 31, INK)
            for k in range(5):
                rect(c, -29, k * 9 - 20, 58, 5, CREAM, 2)
        else:
            for i in range(10):
                c.rotate(36)
                rect(c, -16, -70, 32, 70, GOLD if i % 2 else color, 15)
            disc(c, 0, 0, 20, INK)
        c.restore()
        text(c, 0, 355 - 168, name, 42, WHITE, "title", align=0.5)
        c.restore()


def sequencer(c, events, now, bar, part):
    rect(c, 15, 0, 920, 391, INK, 24)
    text(c, 45, 56, f"Bar {bar + 1} / 2", 32, WHITE, "mono")
    text(
        c,
        900,
        56,
        " ".join(str(e.ms) for e in events if e.edited) + " ms",
        38,
        GOLD,
        "mono",
        align=1,
    )
    x = 196
    unit = 700 / BAR
    for i in range(17):
        px = x + 125 * i * unit
        c.drawLine(px, 84, px, 332, paint(MUTED if i % 4 == 0 else NIGHT, 3))
        if i % 4 == 0:
            text(c, px, 367, str(i * 125), 26, WHITE, "mono", align=0.5)
    for j, name in enumerate(PARTS):
        y = 125 + 80 * j
        text(c, 40, y + 11, name, 31, GOLD if name == part else WHITE, "mono")
        for hit in events:
            if hit.part != name:
                continue
            px = x + hit.ms * unit
            flash = exp(-(now - hit.ms) / 85) if now >= hit.ms else 0
            r = 14 if hit.edited else 6 + hit.gain * 15
            if flash > 0.03:
                disc(c, px, y, r + flash * 17, WHITE, 4)
            disc(c, px, y, r, GOLD if hit.edited else COLORS[j])
            if hit.edited:
                disc(c, px, y, 5, INK)
    px = x + now * unit
    c.drawLine(px, 80, px, 324, paint(WHITE, 4))


def picture(scenes, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    ms = frame * 1000 // FPS
    i, elapsed = divmod(ms, BAR * 2)
    bar, now = divmod(elapsed, BAR)
    scene = scenes[i]
    part = SCORE[scene.name].part
    events = hits(scene, bar)
    a, b, caption = PROMPTS[scene.name]
    paper, enamel = PAGES[scene.name][-2:]
    c.clear(paper)
    x, width = (38, 1004) if portrait else (50, 850)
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
    text(c, x + width, 56, "Python  /  Breakbeat", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 153 if portrait else 181, width, a, b, 76, INK)
    text(c, x, 206 if portrait else 246, caption, 37, INK, limit=width)
    panel = roll_panel if scene.name in ("return", "finish") else editor
    if portrait:
        panel(c, x, 224, width, 351, scene)
        values(c, x, 589, width, 153, scene)
        rect(c, 0, 760, w, 590, enamel)
        c.save()
        c.translate(35, 770)
        c.scale(0.59, 0.59)
        drums(c, events, now, part, ms / 1000)
        c.restore()
        c.save()
        c.translate(832, 879)
        c.scale(0.53, 0.53)
        rack(c, scene, scenes[max(i - 1, 0)], elapsed, now, True)
        c.restore()
        c.translate(56, 998)
        c.scale(1.02, 0.86)
    else:
        panel(c, x, 280, width, 452, scene)
        values(c, x, 750, width, 209, scene)
        for k in range(len(scenes)):
            rect(
                c,
                x + k * 53,
                1000,
                46,
                31 if i == k else 16,
                INK if k <= i else 0x4510162C,
                4,
            )
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(960, 12)
        drums(c, events, now, part, ms / 1000)
        c.save()
        c.translate(475, 510)
        rack(c, scene, scenes[max(i - 1, 0)], elapsed, now, False)
        c.restore()
        c.translate(0, 643)
    sequencer(c, events, now, bar, part)
    left = len(scenes) * BAR * 2 - ms
    if left < 185:
        c.drawColor((int(255 * (1 - left / 185) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
