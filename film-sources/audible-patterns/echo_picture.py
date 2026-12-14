"""A pair of kinetic speaker cabinets plays the question and the dictionary result."""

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
    VIOLET,
    WHITE,
    burst,
    disc,
    heading,
    paint,
    polygon,
    rect,
    text,
)
from echo import CALL, echo
from hit_picture import MUTED, NIGHT

PINK = 0xFFFF98C6
LIME = 0xFFC9F568
PEACOCK = 0xFF075056
PAGES = {
    "opening": (
        "Whose echo",
        "is it?",
        "Play B flat and A flat. Ask for G flat at the end.",
        CREAM,
        BLUE,
    ),
    "lookup": (
        "Inside the",
        "dictionary",
        "The cache stores a reply under its opening notes.",
        GOLD,
        PEACOCK,
    ),
    "reuse": (
        "A cache",
        "hit",
        "The same key brings back the saved phrase.",
        MINT,
        BLUE,
    ),
    "old": (
        "Change the",
        "ending",
        "Ask for D flat. Which note will come back?",
        VIOLET,
        INK,
    ),
    "inspect": (
        "Why",
        "G flat?",
        "The key still holds just the opening notes.",
        PINK,
        INK,
    ),
    "pair": (
        "Build a",
        "tuple",
        "Start fresh. Pair the opening with the last note.",
        CREAM,
        PEACOCK,
    ),
    "repeat": (
        "Try that",
        "key again",
        "The tuple matches. Python reuses the G flat reply.",
        GOLD,
        BLUE,
    ),
    "new": (
        "Change the",
        "ending",
        "Ask for D flat. Which note will come back?",
        VIOLET,
        INK,
    ),
    "store": ("A second", "entry", "The new key stores its own ending.", MINT, PEACOCK),
    "first": (
        "Back to",
        "G flat",
        "Look up the first key. Its reply is still there.",
        BLUE,
        INK,
    ),
    "second": (
        "Switch to",
        "D flat",
        "Change one part of the tuple to select the other reply.",
        CREAM,
        BLUE,
    ),
    "remove": (
        "Remove",
        "one entry",
        "pop takes out G flat. What happens to D flat?",
        PINK,
        PEACOCK,
    ),
    "rebuild": (
        "A cache",
        "miss",
        "The player builds the G flat reply again.",
        LIME,
        BLUE,
    ),
    "return": (
        "Play it",
        "again",
        "This time the lookup finds the rebuilt phrase.",
        GOLD,
        INK,
    ),
    "away": (
        "Two keys,",
        "two replies",
        "The same opening leads to D flat.",
        VIOLET,
        PEACOCK,
    ),
    "home": ("Bring it", "home", "The ending belongs in the key.", CREAM, BLUE),
}
BODY = tuple(getsource(echo).splitlines())
LOOKUP = "notes = echo(cache, key, call, home)"


@lru_cache
def excerpt(scene, home):
    start = f'home = "{home}"'
    pair = "key = (call, home)"
    if scene == "opening":
        return (
            "from echo import echo",
            "cache = {}",
            f"call = {CALL!r}",
            start,
            "key = call",
            LOOKUP,
        )
    if scene in ("lookup", "inspect", "store", "return"):
        return BODY
    if scene == "pair":
        return ("cache = {}", start, pair, LOOKUP, "print(notes)")
    if scene == "remove":
        return ('cache.pop((call, "Gb"))', start, pair, LOOKUP, "print(notes)")
    key = "key = call" if scene in ("old", "reuse") else pair
    return (start, key, LOOKUP, "print(notes)")


def editor(c, x, y, w, h, take, local):
    lines = excerpt(take.scene, take.home)
    if take.scene in ("new", "rebuild") and local >= 2:
        lines = BODY
        cursor = 3 if local < 3 else 4
    elif lines == BODY:
        path = (0, 1, 2)
        cursor = path[min(len(path) - 1, int(local * 1.7))]
    else:
        last = lines.index(LOOKUP)
        cursor = min(int(local * 0.5 * (last + 1)), len(lines) - 1)
    rect(c, x, y, w, h, INK, 23)
    text(c, x + 29, y + 51, "Python", 32, MINT, "mono")
    text(c, x + w - 29, y + 51, "home = " + repr(take.home), 33, CREAM, "mono", align=1)
    c.drawLine(x + 26, y + 72, x + w - 26, y + 72, paint(NIGHT, 3))
    step = min(65, (h - 94) / len(lines))
    for i, line in enumerate(lines):
        cy = y + 72 + (h - 72 - step * len(lines)) / 2 + step * (i + 0.5)
        if i == cursor:
            rect(c, x + 12, cy - 0.48 * step, w - 24, step * 0.96, NIGHT, 8)
            rect(c, x + 12, cy - 0.43 * step, 7, step * 0.86, GOLD, 3)
        text(
            c, x + 29, cy + 12, line, 38, GOLD if i == cursor else WHITE, "mono", w - 58
        )


def memory(c, x, y, w, h, take, local):
    entries = take.after if local >= 2 else take.before
    state = "Look up key" if local < 2 else ("Hit" if take.hit else "Miss  /  Saved")
    if local >= 3 and take.home != take.notes[-1]:
        state = "Hit  /  Wrong ending"
    rect(c, x, y, w, h, INK, 22)
    text(c, x + 29, y + 51, "cache", 35, CREAM, "mono")
    text(
        c,
        x + w - 30,
        y + 51,
        state,
        34,
        GOLD
        if local < 2
        else (PINK if local >= 3 and take.home != take.notes[-1] else MINT),
        "mono",
        align=1,
    )
    c.drawLine(x + 26, y + 73, x + w - 26, y + 73, paint(NIGHT, 3))
    if not entries:
        text(c, x + 32, y + h * 0.69, "{}", 48, MUTED, "mono")
    for j, (key, notes) in enumerate(entries):
        height = (h - 94) / 2
        top = y + 82 + j * height
        selected = key == take.key and local >= 2
        rect(c, x + 14, top, w - 28, height - 6, MINT if selected else NIGHT, 12)
        ink = INK if selected else WHITE
        cy = top + height / 2 + 8
        text(c, x + 30, cy, repr(key), 33, ink, "mono", w * 0.51)
        arrow = x + w * 0.57
        c.drawLine(arrow - 18, cy - 11, arrow + 9, cy - 11, paint(ink, 4))
        polygon(
            c, [(arrow + 17, cy - 11), (arrow + 4, cy - 20), (arrow + 4, cy - 2)], ink
        )
        text(c, x + w - 30, cy, repr(notes), 33, ink, "mono", w * 0.365, 1)


def speaker(c, x, y, size, accent, side, impact, time):
    """Punch the cone forward on each note as the cabinet rocks."""
    c.save()
    c.translate(x, y)
    c.scale(size, size)
    c.rotate(side * (2.6 + 1.3 * sin(time * pi) + impact * 1.2))
    edge = side * 28
    rect(c, -154 + edge, -182 + 18, 308, 364, INK, 31)
    rect(c, -154, -182, 308, 364, INK, 29)
    rect(c, -149, -177, 298, 354, accent, 26)
    for j in range(19):
        rect(c, -126 + j * 14, -156, 6, 312, 0x32101937, 3)
    for dx in (-126, 126):
        for dy in (-154, 154):
            disc(c, dx, dy, 7, INK)
            c.drawLine(dx - 3, dy + 3, dx + 3, dy - 3, paint(WHITE, 2))
    # Inset dial, vents and a large sprung driver.
    disc(c, -69, -111, 48, INK)
    disc(c, -69, -111, 38, CREAM)
    disc(c, -69, -111, 30, NIGHT)
    disc(c, -69, -111, 15 + 7 * impact, accent)
    for j in range(6):
        rect(c, 3, -146 + 12 * j, 107, 7, INK, 3)
    c.translate(0, 55)
    disc(c, 0, 0, 118, INK)
    disc(c, 0, 0, 109, CREAM, 3)
    for j in range(28):
        a = j * pi / 14
        c.drawLine(
            96 * cos(a), 96 * sin(a), 104 * cos(a), 104 * sin(a), paint(accent, 4)
        )
    c.scale(1 + 0.12 * impact, 1 + 0.12 * impact)
    disc(c, 0, 0, 90, NIGHT)
    for radius in (87, 79, 72):
        disc(c, 0, 0, radius, INK, 5)
    c.rotate(time * 38 * side)
    burst(c, 68, accent, 12)
    disc(c, 0, 0, 41, INK)
    disc(c, 0, 0, 31 + 5 * impact, CREAM)
    disc(c, 0, 0, 11, accent)
    c.restore()


def ripples(c, x, y, elapsed, accent, scale):
    if 0 <= elapsed < 0.84:
        t = elapsed / 0.84
        alpha = int(169 * (1 - t))
        disc(
            c,
            x,
            y,
            scale * (98 + 212 * t),
            accent & 0xFFFFFF | alpha << 24,
            scale * (3 + 7 * (1 - t)),
        )


def wave(c, cy, local, level, w):
    # The ribbons carry the pulse across the gap between the two cabinets.
    for j, color in enumerate((PINK, GOLD, MINT)):
        path = skia.Path()
        for k in range(65):
            t = k / 64
            x = 480 + w * (t - 0.5)
            a = level[min(19, int(t * 20))].mean()
            y = cy + sin(pi * t) * (32 + 61 * a) * sin(t * 12 + 2.1 * j - local * 7)
            if k == 0:
                path.moveTo(x, float(y))
            else:
                path.lineTo(x, float(y))
        c.drawPath(path, paint(color, 6))
    t = min(1, max(0, local - 1))
    x = 480 + w * (t - 0.5)
    disc(c, x, cy, 12, CREAM)
    disc(c, x, cy, 6, INK)


def notes(c, mid, y, values, active, accent, compact):
    width = 107 if compact else 126
    height = 70 if compact else 102
    for j, note in enumerate(values):
        left = mid + (j - len(values) / 2) * width
        on = active == j
        lift = 8 if on else 0
        rect(c, left, y + 7, width - 9, height, 0xB0000000, 15)
        rect(c, left, y - lift, width - 9, height, accent if on else CREAM, 15)
        text(
            c,
            left + (width - 9) / 2,
            y - lift + height / 2 + (15 if compact else 19),
            note,
            44 if compact else 53,
            INK,
            "mono",
            align=0.5,
        )


def stage(c, take, time, local, level, compact):
    center = 187 if compact else 446
    scale = 0.73 if compact else 1.05
    offset = 288 if compact else 254
    events = take.events()
    elapsed = [local - step * 0.25 for step, _ in events]
    index = max(i for i, t in enumerate(elapsed) if t >= 0)
    pulse = exp(-6 * elapsed[index])
    for j in range(17):
        x = 16 + j * 58
        for row in range(9 if compact else 17):
            disc(c, x, 20 + row * 60, 2.2, 0x42FFFFFF)
    color = LIME if take.notes[-1] == take.home else PINK
    if not compact:
        rect(c, 52, 43, 856, 103, INK, 19)
        text(c, 80, 108, "Requested", 35, MUTED, "body")
        text(c, 325, 111, take.home, 48, CREAM, "mono", align=0.5)
        c.drawLine(470, 61, 470, 128, paint(NIGHT, 4))
        text(c, 530, 108, "Returned", 35, MUTED, "body")
        text(
            c,
            820,
            111,
            take.notes[-1] if local >= 3 else "?",
            48,
            color if local >= 3 else CREAM,
            "mono",
            align=0.5,
        )
    # The last chorus sends a ring of rotating rays behind each speaker.
    if take.scene in ("rebuild", "return", "away", "home"):
        for side in (-1, 1):
            c.save()
            c.translate(480 + side * offset, center + scale * 55)
            c.rotate(side * 21 * time)
            for j in range(24):
                c.rotate(15)
                r = scale * (247 + 30 * sin(2 * pi * local + j) + 40 * pulse)
                c.drawLine(0, 0, 0, r, paint(0x49FFD448 if side > 0 else 0x495EFAD1, 6))
            c.restore()
    for i, age in enumerate(elapsed):
        x = 480 - offset if i < 2 else 480 + offset
        ripples(c, x, center + scale * 55, age, MINT if i < 2 else GOLD, scale)
    wave(c, center + 45, local, level, offset * 2 - 283 * scale)
    for side, accent, name in ((-1, MINT, "Call"), (1, GOLD, "Echo")):
        x = 480 + side * offset
        active = side == (-1 if index < 2 else 1)
        speaker(c, x, center, scale, accent, side, pulse if active else 0, time)
        text(
            c,
            x,
            center - 146 if compact else center - 223,
            name,
            36 if compact else 44,
            CREAM,
            "title",
            align=0.5,
        )
    # The keys and the current pitch use the same event as the audio.
    mid_y = center - 68
    disc(c, 480, mid_y, 70 + 6 * pulse, INK)
    disc(c, 480, mid_y, 62, MINT if index < 2 else GOLD, 4)
    text(c, 480, mid_y + 18, events[index][1], 51, WHITE, "mono", align=0.5)
    y = 368 if compact else 720
    notes(c, 480 - offset, y, CALL, index, MINT, compact)
    shown = take.notes if local >= 3 else (*CALL, "?")
    notes(c, 480 + offset, y, shown, index - 2, GOLD, compact)
    if not compact:
        for j, (left, right) in enumerate(level):
            for side, amp in ((-1, left), (1, right)):
                h = 12 + min(116, float(amp) * 157)
                x = 480 + side * (22 + j * 21)
                rect(c, x - 7, 974 - h, 14, h, MINT if side < 0 else GOLD, 4)


def picture(takes, frame, portrait, level):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    index = frame // (4 * FPS)
    local = time % 4
    take = takes[index]
    a, b, caption, paper, enamel = PAGES[take.scene]
    ink = CREAM if paper == BLUE else INK
    c.clear(paper)
    x, width = (42, 996) if portrait else (54, 846)
    for j, col in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (j % 2),
            21 + 22 * (j // 2),
            20,
            20,
            col if col != paper else ink,
            8 if j in (0, 3) else 2,
        )
    text(c, x + 59, 56, "Audible Patterns", 32, ink, "title")
    text(c, x + width, 56, "Python  /  Caching", 29, ink, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(ink, 2))
    heading(c, x, 151 if portrait else 182, width, a, b, 74, ink)
    text(c, x, 203 if portrait else 244, caption, 37, ink, limit=width)
    if portrait:
        editor(c, x, 724, width, 338, take, local)
        memory(c, x, 1080, width, 242, take, local)
    else:
        editor(c, x, 287, width, 401, take, local)
        memory(c, x, 714, width, 279, take, local)
        for j in range(len(takes)):
            rect(
                c,
                x + j * 53,
                1023,
                46,
                15 if j != index else 27,
                ink if j <= index else 0x4710162C,
                5,
            )
    c.save()
    if portrait:
        rect(c, 0, 228, 1080, 474, enamel)
        c.translate(60, 228)
        c.clipRect(skia.Rect.MakeXYWH(-60, 0, 1080, 474))
    else:
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(955, 0)
        c.clipRect(skia.Rect.MakeXYWH(-5, 0, 970, 1080))
    stage(c, take, time, local, level, portrait)
    c.restore()
    fade = time - 4 * len(takes) + 0.48
    if fade > 0:
        c.drawColor((int(255 * min(1, fade / 0.45) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
