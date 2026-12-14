"""Follow a note from two Python calls through the moving effects rack to the grid."""

from functools import lru_cache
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
    WHITE,
    burst,
    disc,
    heading,
    paint,
    polar,
    polygon,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK
from order import GRID, LATER, SOURCE, delay, snap, trace

LIME = 0xFFDCFA76
PLUM = 0xFF4523A2
TEAL = 0xFF005653
CORAL = 0xFFFF7956
PAGES = {
    "raw": (
        "Does the order",
        "matter?",
        "The second note starts at 460 milliseconds.",
        CREAM,
        BLUE,
    ),
    "snap": ("Snap", "to the grid", "Move to the nearest 250 ms mark.", MINT, TEAL),
    "delay": (
        "Add",
        "100 ms",
        "Start again at 460. This time, shift the note later.",
        GOLD,
        PLUM,
    ),
    "first": (
        "Snap,",
        "then delay",
        "Read the inner call first. Listen just after the click.",
        CREAM,
        BLUE,
    ),
    "reverse": (
        "Delay,",
        "then snap",
        "The note now lands right on the click.",
        PINK,
        PLUM,
    ),
    "compare": (
        "100 ms",
        "earlier",
        "Swapping the calls moved the note from 600 to 500.",
        LIME,
        TEAL,
    ),
    "pipeline": (
        "Pass in",
        "the functions",
        "Each return value becomes the next input.",
        MINT,
        BLUE,
    ),
    "forward": (
        "Follow",
        "each step",
        "The tuple keeps the order of the calls.",
        GOLD,
        PLUM,
    ),
    "back": ("Swap", "the calls", "The last snap brings 560 back to 500.", CREAM, BLUE),
    "edge": (
        "Try",
        "a later note",
        "Start at 560. Will the same swap move it earlier?",
        PINK,
        TEAL,
    ),
    "half": (
        "Find",
        "the midpoint",
        "At 625, the tie goes to the later mark.",
        LIME,
        PLUM,
    ),
    "second": ("Snap", "first", "560 is closer to 500. Now add 100.", MINT, BLUE),
    "cross": ("Delay", "first", "660 crosses the midpoint. Snap to 750.", GOLD, PLUM),
    "difference": (
        "150 ms",
        "later",
        "The same swap moved this note the other way.",
        CREAM,
        TEAL,
    ),
    "return": (
        "Back",
        "to 460",
        "Can you hear the note fall behind the click?",
        PINK,
        BLUE,
    ),
    "finish": ("One last", "swap", "The note and the click land together.", GOLD, PLUM),
}


@lru_cache
def code(scene):
    name = scene.name
    if name == "raw":
        return (f"GRID = {GRID}", f"start = {SOURCE}", "print(start)"), 2
    if name in ("snap", "delay"):
        edit = scene.steps[0]
        lines = getsource(edit).splitlines()
        return (*lines, f"print({name}(start))"), len(lines) - 1
    if name in ("first", "reverse"):
        a, b = scene.steps
        return (
            f"ms = {a.__name__}(start)",
            f"ms = {b.__name__}(ms)",
            f"print({b.__name__}({a.__name__}(start)))",
        ), 2
    if name in ("compare", "difference"):
        return ("a = delay(snap(start))", "b = snap(delay(start))", "print(b - a)"), 2
    if name == "pipeline":
        return tuple(getsource(trace).splitlines()), 3
    if name == "edge":
        return (f"start = {LATER}", "print(start)"), 0
    if name == "half":
        return ("print(snap(start))", "print(snap(624))", "print(snap(625))"), 2
    a, b = scene.steps
    lines = (f"steps = ({a.__name__}, {b.__name__})", "print(trace(start, steps))")
    if name == "return":
        return (f"start = {SOURCE}", *lines), 1
    return lines, 0


def editor(c, x, y, w, h, scene):
    lines, active = code(scene)
    rect(c, x, y, w, h, INK, 24)
    text(c, x + 28, y + 49, "Python", 35, MINT, "mono")
    text(c, x + w - 28, y + 49, "order.py", 31, CREAM, "mono", align=1)
    c.drawLine(x + 26, y + 66, x + w - 26, y + 66, paint(NIGHT, 3))
    gap = min(69, (h - 84) / len(lines))
    for j, line in enumerate(lines):
        cy = y + 66 + (h - 66 - gap * len(lines)) / 2 + gap * (j + 0.5)
        if j == active:
            rect(c, x + 12, cy - gap * 0.47, w - 24, gap * 0.94, GOLD, 8)
        text(
            c,
            x + 29,
            cy + 12,
            line,
            min(41, int(gap * 0.82)),
            INK if j == active else WHITE,
            "mono",
            w - 58,
        )


def values(c, x, y, w, h, s):
    fields = [("Input", s.source)]
    for i, step in enumerate(s.steps):
        fields.append((step.__name__ + "()", s.times[i + 1]))
    if s.name in ("compare", "difference"):
        a = delay(snap(s.source))
        b = snap(delay(s.source))
        fields = [("Snap first", a), ("Delay first", b), ("Change", f"{b - a:+}")]
    elif s.name == "half":
        fields = [(f"snap({n})", snap(n)) for n in (s.source, 624, 625)]
    elif len(fields) == 1:
        fields.extend([("Grid", GRID), ("Start", s.source)])
    elif len(fields) == 2:
        fields.append(("Change", f"{s.onset - s.source:+}"))
    rect(c, x, y, w, h, INK, 24)
    for j, (label, val) in enumerate(fields):
        left = x + w * (0.036 + j * 0.325)
        text(c, left, y + h * 0.34, label, 33, MUTED, "mono", 0.29 * w)
        text(
            c,
            left,
            y + h * 0.78,
            str(val) + " ms",
            49,
            {"snap()": MINT, "delay()": PINK}.get(label, (CREAM, MINT, GOLD)[j]),
            "mono",
            0.29 * w,
        )


def wheel(c, scene, arr, ms, time, levels):
    # One turn spans a bar. Use the edited time for the second note.
    count = sum(arr.groups)
    step = 360 / count
    angle = 360 * ms / arr.bar_ms
    age = (ms - scene.onset) % arr.bar_ms
    pulse = exp(-age / 130)
    c.save()
    c.rotate(time * 11)
    for k in range(40):
        c.rotate(9)
        h = 12 + float(max(levels[k % 20])) * 60
        rect(c, -7, 229, 14, h, (CREAM, MINT, GOLD, PINK)[k // 10], 6)
    c.restore()
    disc(c, 0, 10, 235, INK)
    disc(c, 0, 0, 233, WHITE)
    disc(c, 0, 0, 224, INK)
    for r in range(112, 222, 12):
        disc(c, 0, 0, r, NIGHT, 2)
    for k in range(count):
        a = k * step
        x, y = polar(a, 206)
        c.drawLine(*polar(a, 113), *polar(a, 192), paint(NIGHT, 6))
        if k % arr.groups[0] == 0:
            polygon(c, [(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)], MINT)
        else:
            disc(c, x, y, 6, WHITE)
    c.save()
    c.rotate(angle)
    c.drawLine(0, -102, 0, -219, paint(WHITE, 5))
    polygon(c, [(-15, -228), (15, -228), (0, -206)], GOLD)
    c.restore()
    for j, (slot, note) in enumerate(arr.motif):
        at = scene.onset if j == 1 else slot * GRID
        x, y = polar(at * 360 / arr.bar_ms, 157)
        impact = exp(-((ms - at) % arr.bar_ms) / 80)
        if j == 1:
            disc(c, x, y, 33 + 11 * impact, CREAM, 4)
        disc(c, x, y, 26 + 6 * impact, GOLD if j == 1 else MINT)
        disc(c, x, y, 8, INK)
    c.save()
    c.rotate(-time * 31)
    petals = 12 if count == 8 else 9
    for j in range(petals):
        c.rotate(360 / petals)
        c.drawOval(
            skia.Rect.MakeXYWH(-20, -96 - pulse * 20, 40, 91 + pulse * 20),
            paint((PINK, MINT, CREAM)[j % 3]),
        )
    c.rotate(time * 80)
    burst(c, 76 + 15 * pulse, CORAL, 8)
    c.restore()
    disc(c, 0, 0, 54, GOLD if age < 118 else INK)
    text(c, 0, 14, arr.meter, 39, INK if age < 118 else WHITE, "mono", align=0.5)


def module(c, edit, result, t, label):
    color = MINT if edit == snap else PINK if edit == delay else MUTED
    rect(c, -195, -70, 390, 157, INK, 20)
    rect(c, -195, -78, 390, 150, color, 20)
    rect(c, -181, -64, 109, 122, INK, 13)
    if edit == snap:
        for j in range(3):
            rect(c, -165 + 33 * j, -43, 8, 80, NIGHT, 3)
        x = -128 + 26 * cos(2 * pi * t) ** 3
        disc(c, x, 0, 17, color)
        disc(c, x, 0, 6, INK)
    elif edit == delay:
        for j in range(3):
            disc(c, -151 + 23 * j, 0, 17, (0xFF743655, 0xFFB95D8A, PINK)[j])
        disc(c, -105, 0, 6, INK)
    else:
        c.drawLine(-164, 0, -89, 0, paint(MUTED, 6))
    text(c, -50, -13, edit.__name__ if edit else label, 41, INK, "title")
    text(c, -49, 42, str(result) + " ms", 37, INK, "mono")


def rack(c, s, previous, elapsed, now, portrait):
    if s.steps and s.steps == previous.steps[::-1] and len(s.steps) == 2:
        p = min(1, elapsed / 440)
        ease = p * p * (3 - 2 * p)
    else:
        ease = 1
    if ease == 1:
        if portrait:
            polygon(c, [(-14, -8), (14, -8), (0, 11)], WHITE)
        else:
            polygon(c, [(-10, -14), (-10, 14), (11, 0)], WHITE)
    for j in (0, 1):
        y = (-1 if j == 0 else 1) * (102 if portrait else 219)
        c.save()
        along = y * (2 * ease - 1)
        across = (-1 if j else 1) * (105 if portrait else 49) * sin(pi * ease)
        c.translate(*((across, along) if portrait else (along, across)))
        scale = 1 - 0.49 * sin(pi * ease)
        c.scale(scale, scale)
        edit = s.steps[j] if len(s.steps) > j else None
        label = "Grid" if not j else "Note"
        result = GRID if not s.steps and j == 0 else s.times[min(j + 1, len(s.steps))]
        module(c, edit, result, now / 1000, label)
        c.restore()


def lane(c, x, y, w, h, s, ms):
    rect(c, x, y, w, h, INK, 24)
    left = x + 68
    scale = (w - 136) / 1000
    mid = y + h * 0.57
    text(c, x + 30, y + 44, "Second note", 33, CREAM, "title")
    text(c, x + w - 30, y + 44, f"{s.onset} ms", 34, GOLD, "mono", align=1)
    c.drawLine(left, mid, left + 1000 * scale, mid, paint(MUTED, 4))
    for n in range(0, 1001, 250):
        pos = left + scale * n
        rect(c, pos - 4, mid - 24, 8, 48, MINT, 4)
        text(c, pos, y + h - 17, str(n), 28, WHITE, "mono", align=0.5)
    if ms < 1000:
        pos = left + scale * ms
        c.drawLine(pos, mid - 34, pos, mid + 32, paint(WHITE, 5))
    dot = left + s.onset * scale
    disc(
        c,
        dot,
        mid,
        19 + 10 * exp(-max(0, ms - s.onset) / 130) if ms >= s.onset else 18,
        GOLD,
    )
    disc(c, dot, mid, 7, INK)


def picture(scenes, arr, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    ms = frame * 1000 // FPS
    i, elapsed = divmod(ms, arr.scene_ms)
    now = elapsed % arr.bar_ms
    s = scenes[i]
    a, b, caption, paper, enamel = PAGES[s.name]
    if arr.meter == "6/8":
        enamel = {BLUE: 0xFF8D324D, TEAL: 0xFF344497, PLUM: 0xFF005856}[enamel]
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
    text(c, x + width, 56, "Python  /  Functions", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 150 if portrait else 181, width, a, b, 75, INK)
    text(c, x, 201 if portrait else 246, caption, 36, INK, limit=width)
    if portrait:
        editor(c, x, 787, width, 354, s)
        values(c, x, 1156, width, 168, s)
        rect(c, 0, 220, 1080, 548, enamel)
        c.translate(0, 220)
        lane(c, 32, 376, 1016, 157, s, now)
    else:
        editor(c, x, 284, width, 463, s)
        values(c, x, 767, width, 210, s)
        for j in range(len(scenes)):
            rect(
                c,
                x + 53 * j,
                1016,
                46,
                30 if i == j else 17,
                INK if i >= j else 0x4510162C,
                5,
            )
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(950, 0)
        lane(c, 44, 817, 882, 215, s, now)
    c.save()
    c.translate(270 if portrait else 485, 183 if portrait else 315)
    scale = 0.61 if portrait else 1.03
    c.scale(scale, scale)
    wheel(c, s, arr, now, ms / 1000, levels)
    c.restore()
    if portrait:
        c.translate(791, 186)
        c.scale(0.91, 0.91)
    else:
        c.translate(485, 699)
    rack(c, s, scenes[max(0, i - 1)], elapsed, now, portrait)
    remaining = len(scenes) * arr.scene_ms - ms
    if remaining < 240:
        c.drawColor(
            (int(255 * min(1, (240 - remaining) / 210) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
