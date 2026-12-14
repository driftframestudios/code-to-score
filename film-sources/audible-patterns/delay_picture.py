"""A four-bar instrument and a delay plot share the score's millisecond clock."""

from functools import lru_cache
from inspect import getsource
from math import exp, sin
from statistics import mean

import skia
from PIL import Image

from delays import (
    BAR_MS,
    BEAT_MS,
    SCENE_MS,
    aligned,
    peaks,
    spike,
    split,
    starts,
    steady,
)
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
    burst,
    disc,
    heading,
    paint,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK

LIME = 0xFFDCFA76
TEAL = 0xFF005450
PLUM = 0xFF492198
RUST = 0xFF963826
JADE = 0xFF006A61
PAGES = {
    "pulse": (
        "What did the",
        "average hide?",
        "Listen for the click and the note together.",
        CREAM,
        BLUE,
    ),
    "steady": (
        "A small",
        "gap",
        "Each note arrives 60 milliseconds after the click.",
        MINT,
        TEAL,
    ),
    "spike": (
        "One long",
        "gap",
        "Listen to the third beat. How late is the note?",
        GOLD,
        PLUM,
    ),
    "mean": (
        "Same",
        "average",
        "Both takes add up to 240 ms over four notes.",
        CREAM,
        BLUE,
    ),
    "max": (
        "How late",
        "was it?",
        "The longest wait grew from 60 to 240 ms.",
        PINK,
        PLUM,
    ),
    "locate": (
        "Which",
        "beat?",
        "Count from one. Keep each beat with the longest wait.",
        LIME,
        TEAL,
    ),
    "move": (
        "Move",
        "the gap",
        "Shift the delays left. The longest wait stays the same.",
        GOLD,
        BLUE,
    ),
    "split": (
        "Split",
        "the delay",
        "Put 120 ms on beat two and 120 on beat four.",
        MINT,
        PLUM,
    ),
    "first": (
        "The first",
        "match",
        "index() stops at beat two. Listen for the fourth.",
        CREAM,
        TEAL,
    ),
    "both": ("Keep", "both beats", "Both waits reach the maximum.", VIOLET, BLUE),
    "even": (
        "Four equal",
        "waits",
        "All four beats tie for the longest delay.",
        GOLD,
        PLUM,
    ),
    "third": (
        "Back to",
        "beat three",
        "The average holds steady. The longest wait jumps.",
        CREAM,
        BLUE,
    ),
    "second": (
        "Same peak,",
        "new beat",
        "The long wait moved from beat three to beat two.",
        MINT,
        TEAL,
    ),
    "pair": (
        "Where did",
        "you hear it?",
        "Both notes arrive 120 ms late. The mean is 60 ms.",
        PINK,
        PLUM,
    ),
}


@lru_cache
def code(scene):
    name = scene.name
    if name == "pulse":
        return (
            "from statistics import mean",
            f"aligned = {aligned}",
            "print(mean(aligned))",
        ), 2
    if name == "steady":
        return (f"steady = {steady}", "print(sum(steady))", "print(mean(steady))"), 2
    if name == "spike":
        return (f"spike = {spike}", "print(sum(spike))", "print(mean(spike))"), 0
    if name == "mean":
        return (
            "a = mean(steady)",
            "b = mean(spike)",
            "print(a, b)",
            "print(a == b)",
        ), 2
    if name == "max":
        return ("print(max(steady))", "print(max(spike))", "print(mean(spike))"), 1
    if name == "locate":
        return (*getsource(peaks).splitlines(), "print(peaks(spike))"), 3
    if name == "move":
        return (
            "moved = spike[1:] + spike[:1]",
            "print(moved)",
            "print(peaks(moved))",
        ), 0
    if name == "split":
        return (f"split = {split}", "print(mean(split))", "print(max(split))"), 0
    if name == "first":
        return ("high = max(split)", "first = split.index(high) + 1", "print(first)"), 1
    if name == "both":
        return (*getsource(peaks).splitlines(), "print(peaks(split))"), 4
    var = {"even": "steady", "third": "spike", "second": "moved", "pair": "split"}[name]
    return (
        f"delays = {var}",
        "print(mean(delays))",
        "print(max(delays))",
        "print(peaks(delays))",
    ), 3


def editor(c, x, y, w, h, scene):
    lines, active = code(scene)
    rect(c, x, y, w, h, INK, 24)
    text(c, x + 26, y + 48, "Python", 34, MINT, "mono")
    text(c, x + w - 28, y + 48, "delays.py", 30, CREAM, "mono", align=1)
    c.drawLine(x + 24, y + 65, x + w - 24, y + 65, paint(NIGHT, 3))
    gap = min(65, (h - 82) / len(lines))
    for j, line in enumerate(lines):
        cy = y + 65 + (h - 65 - gap * len(lines)) / 2 + gap * (j + 0.5)
        if j == active:
            rect(c, x + 12, cy - 0.47 * gap, w - 24, gap * 0.94, GOLD, 7)
        text(
            c,
            x + 28,
            cy + 12,
            line,
            min(39, int(gap * 0.82)),
            INK if j == active else WHITE,
            "mono",
            w - 58,
        )


def readout(c, x, y, w, h, scene):
    d = scene.delays
    fields = (
        ("Mean", f"{mean(d)} ms"),
        ("Max", f"{max(d)} ms"),
        ("Peak beats", str(peaks(d))),
    )
    if scene.name in ("pulse", "steady", "spike"):
        fields = (("Total", f"{sum(d)} ms"), ("Notes", "4"), ("Mean", f"{mean(d)} ms"))
    elif scene.name == "mean":
        fields = (
            ("Steady", f"{mean(steady)} ms"),
            ("Spike", f"{mean(spike)} ms"),
            ("Equal?", str(mean(steady) == mean(spike))),
        )
    elif scene.name == "max":
        fields = (
            ("Steady max", f"{max(steady)} ms"),
            ("Spike max", f"{max(spike)} ms"),
            ("Mean", f"{mean(d)} ms"),
        )
    elif scene.name == "first":
        fields = (*fields[:2], ("First beat", str(d.index(max(d)) + 1)))
    rect(c, x, y, w, h, INK, 24)
    for j, (label, value) in enumerate(fields):
        px = x + w * (0.032, 0.323, 0.62)[j]
        text(c, px, y + h * 0.34, label, 31, MUTED, "mono", w * 0.27)
        text(
            c,
            px,
            y + h * 0.78,
            value,
            51,
            (MINT, GOLD, WHITE)[j],
            "mono",
            w * (0.35 if j == 2 else 0.265),
        )


def instrument(c, scene, motif, ms, peaks_history, wood):
    """Animate the striker through its arc. The bar lights on the first frame at or after contact."""
    col = (MINT, GOLD, PINK, LIME) if not wood else (GOLD, 0xFFFF9965, CREAM, MINT)
    beat = ms // BEAT_MS
    clock_phase = (ms % BEAT_MS) / BEAT_MS
    note_names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    rect(c, 0, 0, 900, 458, INK, 34)
    text(c, 32, 61, "Beat " + str(beat + 1), 43, CREAM, "title")
    text(c, 862, 60, "96 BPM", 37, CREAM, "mono", align=1)
    for j in range(20):
        h = 9 + 59 * float(max(peaks_history[j]))
        rect(c, 253 + j * 20, 45 - h / 2, 13, h, col[j // 5], 6)
    rect(c, 24, 87, 852, 320, NIGHT, 20)
    for j, at in enumerate(starts(scene.delays)):
        x = 144 + j * 204
        age = (ms - at) % BAR_MS
        t = min(1, age / 290)
        strike = exp(-4 * t)
        # Start the mallet swing a fraction of a beat before the sound.
        approach = max(0, 1 - (BAR_MS - age) / 205)
        swing = max(approach**2, (1 - min(1, max(0, age - 22) / 268)) ** 3)
        base = col[j]
        c.save()
        c.translate(x, 238)
        c.rotate(2 * strike * sin(t * 24))
        length = 219 - 6 * (motif[j] - 64)
        rect(c, -74, -78, 148, length, INK, 16)
        rect(c, -68, -85, 136, length - 4, WHITE if age < 90 else base, 13)
        for line in range(3):
            rect(c, -47, -73 + 8 * line, 94, 4, 0x69000000, 2)
        if length > 180:
            rect(c, -46, length - 110, 92, 7, 0x56000000, 3)
        if age < 490:
            c.save()
            c.rotate(age / 6 if j % 2 else -age / 6)
            burst(c, 61 + 6 * strike, 0x59000000, 9 if wood else 12)
            disc(c, 0, 0, 53, base)
            c.restore()
        text(c, 0, 24, note_names[motif[j] % 12], 66, INK, "title", 110, align=0.5)
        if age < 290:
            for side in (-1, 1):
                c.save()
                c.translate(side * (76 + t * 18), -43 - 30 * t)
                c.rotate(t * 125)
                burst(c, (1 - t) * 30, base, 4)
                c.restore()
        c.restore()
        c.save()
        c.translate(x - 67, 117)
        c.rotate(24.5 * swing - 18)
        rect(c, -4, -8, 95, 16, INK, 8)
        rect(c, 0, -4, 91, 8, CREAM, 4)
        disc(c, 0, 0, 15, INK)
        disc(c, 0, 0, 8, base)
        disc(c, 89, 0, 26, INK)
        disc(c, 89, 0, 19, base)
        disc(c, 84, -5, 6, WHITE)
        c.restore()
        pulse = exp(-5 * clock_phase) if j == beat else 0
        rect(
            c,
            x - 65,
            418,
            130,
            14,
            WHITE if pulse > 0.35 else base if beat == j else NIGHT,
            7,
        )


def graph(c, scene, previous, ms, elapsed):
    """A full block spans 60 ms. The label gives the destination during a move."""
    rect(c, 0, 0, 900, 480, INK, 30)
    text(c, 30, 57, "Delay by beat", 42, WHITE, "title")
    text(c, 867, 55, "ms", 36, MUTED, "mono", align=1)
    floor = 406
    scale = 1.10
    width = 166
    u = min(1, elapsed / 520)
    u = u * u * (3 - 2 * u)
    for j in range(5):
        y = floor - 60 * scale * j
        text(c, 99, y + 12, str(j * 60), 34, MUTED, "mono", align=1)
        c.drawLine(119, y, 868, y, paint(NIGHT, 3))
    for j, (start, finish) in enumerate(
        zip(previous.delays, scene.delays, strict=True)
    ):
        x = 218 + j * 183
        delay = start + u * (finish - start)
        active = ms // BEAT_MS == j
        col = GOLD if finish > scene.average else MINT
        h = delay * scale
        for k in range(4):
            size = min(66, h - 66 * k)
            if size > 3:
                rect(c, x - width / 2, floor - k * 66 - size, width, size - 3, col, 9)
        if h < 4:
            rect(c, x - width / 2, floor - 5, width, 6, MINT, 3)
        text(c, x, floor - h - 15, str(finish), 40, CREAM, "mono", align=0.5)
        if active:
            rect(c, x - 41, 416, 82, 53, CREAM, 13)
        text(c, x, 456, str(j + 1), 37, INK if active else WHITE, "mono", align=0.5)
    line = floor - scene.average * scale
    for j in range(25):
        c.drawLine(121 + j * 30, line, 137 + j * 30, line, paint(INK, 8))
        c.drawLine(121 + j * 30, line, 137 + j * 30, line, paint(WHITE, 4))
    text(c, 867, 96, f"Mean {scene.average}", 30, MINT, "mono", align=1)


def strip(c, x, y, width, scene, now):
    rect(c, x, y, width, 144, INK, 24)
    start = x + 127
    unit = (width - 160) / BAR_MS
    for j, (label, color) in enumerate((("Click", CREAM), ("Note", GOLD))):
        cy = y + 43 + 57 * j
        text(c, x + 23, cy + 10, label, 30, color, "title")
        c.drawLine(start, cy, start + unit * BAR_MS, cy, paint(NIGHT, 5))
    for i, at in enumerate(starts(scene.delays)):
        click = i * BEAT_MS
        a = start + click * unit
        b = start + at * unit
        c.drawLine(a, y + 43, b, y + 100, paint(MUTED, 4))
        r = 16 + 7 * exp(-((now - at) % BAR_MS) / 100)
        rect(c, a - 13, y + 30, 26, 26, CREAM, 4)
        disc(c, b, y + 100, r, GOLD)
        disc(c, b, y + 100, 7, INK)
    pos = start + now * unit
    c.drawLine(pos, y + 12, pos, y + 131, paint(MINT, 5))


def picture(scenes, mix, wood, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    ms = frame * 1000 // FPS
    i, elapsed = divmod(ms, SCENE_MS)
    now = elapsed % BAR_MS
    scene = scenes[i]
    a, b, caption, paper, enamel = PAGES[scene.name]
    if wood:
        enamel = {BLUE: JADE, TEAL: RUST, PLUM: 0xFF324093}[enamel]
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
    text(c, x + width, 56, "Python  /  Timing", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(INK, 2))
    heading(c, x, 150 if portrait else 181, width, a, b, 75, INK)
    text(c, x, 201 if portrait else 246, caption, 36, INK, limit=width)
    if portrait:
        editor(c, x, 733, width, 417, scene)
        readout(c, x, 1166, width, 158, scene)
        rect(c, 0, 220, 1080, 496, enamel)
        strip(c, 22, 541, 1036, scene, now)
        c.translate(21, 257)
        c.scale(0.565, 0.565)
    else:
        editor(c, x, 284, width, 460, scene)
        readout(c, x, 765, width, 211, scene)
        for j in range(len(scenes)):
            rect(
                c,
                x + 60 * j,
                1016,
                52,
                29 if i == j else 17,
                INK if i >= j else 0x4510162C,
                5,
            )
        rect(c, 950, 0, 970, 1080, enamel)
        strip(c, 985, 908, 900, scene, now)
        c.translate(985, 25)
        c.scale(1, 0.86)
    instrument(c, scene, mix.motif, now, levels, wood)
    c.translate(939 if portrait else 0, -11 if portrait else 499)
    graph(c, scene, scenes[max(0, i - 1)], now, elapsed)
    remain = len(scenes) * SCENE_MS - ms
    if remain < 306:
        c.drawColor(
            (int(255 * min(1, (306 - remain) / 280) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
