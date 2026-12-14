"""Did the hit land? A two-stick drum machine follows the stored Python beats."""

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
    burst,
    disc,
    heading,
    paint,
    polygon,
    rect,
    text,
)
from hits import Scene, add

NIGHT = 0xFF1F2D4F
MUTED = 0xFFA8BBDA
PINK = 0xFFFF9FC3
WHITE = 0xFFFFFCF3
BARS = 2
SCENES = {
    Scene.FIRST: (
        "Did the hit",
        "land?",
        "The first snare takes beat 2. Beat 4 is open.",
        CREAM,
        BLUE,
        RED,
    ),
    Scene.LOST: (
        "A missing",
        "reply",
        "The player saved the hit. Its reply got lost.",
        GOLD,
        INK,
        MINT,
    ),
    Scene.DOUBLE: (
        "One extra",
        "snare",
        "The caller retries. A second append fills beat 4.",
        RED,
        INK,
        GOLD,
    ),
    Scene.RESET: (
        "Give each hit",
        "an ID",
        "A dictionary can remember each command.",
        VIOLET,
        BLUE,
        MINT,
    ),
    Scene.SAVE: (
        "Save the",
        "beat",
        "K7 is new. Store the sound and beat together.",
        CREAM,
        BLUE,
        RED,
    ),
    Scene.TIMEOUT: (
        "Lose the",
        "reply again",
        "K7 is still in the score. What will a retry do?",
        GOLD,
        INK,
        MINT,
    ),
    Scene.REPLAY: (
        "Return",
        "beat 2",
        "Same ID, same sound. Beat 4 stays open.",
        MINT,
        BLUE,
        GOLD,
    ),
    Scene.CONFLICT: (
        "Same ID,",
        "new sound?",
        "K7 already means snare. The player rejects the clap.",
        PINK,
        INK,
        RED,
    ),
    Scene.PREDICT: (
        "What about",
        "K8?",
        "Same snare, fresh ID. Which beat will it get?",
        BLUE,
        GOLD,
        VIOLET,
    ),
    Scene.SECOND: (
        "Now play",
        "beat 4",
        "K8 asks for a second snare on purpose.",
        MINT,
        BLUE,
        RED,
    ),
    Scene.FULL: (
        "Both beats",
        "taken",
        "A retry of K7 still returns its original beat.",
        VIOLET,
        INK,
        GOLD,
    ),
    Scene.RESULT: (
        "Two IDs,",
        "two hits",
        "Idempotency keeps retries from adding hits.",
        CREAM,
        BLUE,
        MINT,
    ),
}


@lru_cache
def excerpt(scene):
    """Show the two paths through the actual function, with continuing line numbers."""
    source = getsource(add).splitlines()
    body = source[source.index("    if key in score:") :]
    lookup = (source[0], *body[:5])
    write = tuple(body[5:])
    first = ("beats = (2, 4)", "hits = []", 'hits.append("snare")')
    pattern = "list(zip(beats, hits))"
    if scene == Scene.FIRST:
        return (*first, pattern, '# [(2, "snare")]'), 2, 1, "A list of hits"
    if scene == Scene.LOST:
        return (*first, "# Reply lost. Try again?"), 3, 1, "The original command"
    if scene == Scene.DOUBLE:
        return (
            (*first, 'hits.append("snare")', pattern, '# [(2, "snare"), (4, "snare")]'),
            3,
            1,
            "Retry with append",
        )
    if scene == Scene.RESET:
        return (
            ("score = {}", 'key = "K7"', 'sound = "snare"', "key in score  # False"),
            3,
            1,
            "A key for each command",
        )
    if scene == Scene.SAVE:
        return write, 3, 7, 'add(score, "K7", "snare")'
    if scene == Scene.TIMEOUT:
        return (
            (
                '"K7" in score  # True',
                'sound, beat = score["K7"]',
                "print(sound, beat)",
                "# snare 2",
            ),
            1,
            1,
            "Look up the saved hit",
        )
    if scene in (Scene.REPLAY, Scene.FULL):
        return lookup, 5, 1, 'add(score, "K7", "snare")'
    if scene == Scene.CONFLICT:
        return lookup, 4, 1, 'add(score, "K7", "clap")'
    if scene == Scene.PREDICT:
        return (
            (
                'key = "K8"',
                'sound = "snare"',
                "key in score  # False",
                "len(score)    # 1",
            ),
            2,
            1,
            "Predict the next beat",
        )
    if scene == Scene.SECOND:
        return write, 2, 7, 'add(score, "K8", "snare")'
    return (
        (
            "for key in score:",
            "    sound, beat = score[key]",
            "    print(key, sound, beat)",
            "",
            "# K7 snare 2",
            "# K8 snare 4",
        ),
        2,
        1,
        "Read the score",
    )


# Follow only the branch that runs, then hold its result for the second bar.
PATHS = {
    Scene.FIRST: (0, 1, 2, 3, 4),
    Scene.DOUBLE: (3, 4, 5),
    Scene.SAVE: (0, 2, 3, 4),
    Scene.SECOND: (0, 2, 3, 4),
    Scene.REPLAY: (1, 2, 3, 5),
    Scene.FULL: (1, 2, 3, 5),
    Scene.CONFLICT: (1, 2, 3, 4),
    Scene.RESULT: (0, 1, 2, 4, 5),
}


def editor(c, x, y, w, h, take, time):
    lines, active, first, title = excerpt(take.scene)
    path = PATHS.get(take.scene)
    if path:
        step = int((time % 4) * 2)
        active = path[min(step, len(path) - 1)]
    rect(c, x, y, w, h, INK, 22)
    text(c, x + 32, y + 54, title, 36, MINT, "mono", w - 66)
    c.drawLine(x + 28, y + 79, x + w - 28, y + 79, paint(NIGHT, 3))
    dy = (h - 104) / 6
    start = y + 79 + (h - 79 - len(lines) * dy) / 2
    for j, line in enumerate(lines):
        yy = start + j * dy
        if j == active:
            rect(c, x + 13, yy, w - 26, dy, NIGHT, 8)
            rect(c, x + 13, yy, 7, dy, GOLD, 3)
        text(c, x + 66, yy + 0.71 * dy, str(first + j), 27, MUTED, "mono", align=1)
        text(
            c,
            x + 90,
            yy + 0.74 * dy,
            line,
            40,
            GOLD if j == active else CREAM,
            "mono",
            w - 113,
        )


def ticket(c, x, y, w, take, time):
    """The left-hand record survives a lost reply."""
    if take.scene in (Scene.LOST, Scene.TIMEOUT):
        status = "Reply lost"
    elif take.scene == Scene.CONFLICT:
        status = "ValueError"
    elif take.reply:
        status = f"Returned {take.reply}"
    elif take.scene == Scene.PREDICT:
        status = "K8 pending"
    elif take.scene == Scene.RESET:
        status = "Empty"
    else:
        status = "Saved"
    rect(c, x + 5, y + 7, w, 206, INK, 14)
    rect(c, x, y, w, 206, WHITE, 14)
    color = RED if status in ("Reply lost", "ValueError") else MINT
    text(c, x + 30, y + 54, "Player memory", 34, INK, "title")
    c.save()
    phase = time % 4
    c.translate(0, -14 * exp(-12 * phase) * sin(phase * 30))
    rect(c, x + w - 283, y + 13, 258, 57, color, 10)
    text(c, x + w - 154, y + 53, status, 32, INK, "mono", align=0.5)
    c.restore()
    for i in range(35):
        rect(c, x + 22 + i * (w - 40) / 35, y + 82, 10, 3, INK)
    if take.records:
        for i, (key, (sound, beat)) in enumerate(take.records):
            text(
                c,
                x + 33,
                y + 132 + 49 * i,
                f'score["{key}"] = ("{sound}", {beat})',
                37,
                INK,
                "mono",
                w - 60,
            )
    elif take.scene == Scene.RESET:
        text(c, x + 33, y + 154, "score = {}", 40, INK, "mono")
    else:
        text(
            c,
            x + 33,
            y + 154,
            f"hits = {['snare'] * len(take.beats)}",
            38,
            INK,
            "mono",
            w - 66,
        )


def oval(c, x, y, w, h, color, stroke=0):
    c.drawOval(skia.Rect.MakeXYWH(x - w, y - h, 2 * w, 2 * h), paint(color, stroke))


def shell(c, accent, angle):
    """Project the tension rods and the rotating print around a cylinder."""
    oval(c, 0, 175, 301, 128, INK)
    oval(c, 0, 164, 296, 125, CREAM)
    rect(c, -297, 0, 594, 162, INK)
    oval(c, 0, 145, 297, 125, INK)
    oval(c, 0, 140, 288, 117, accent)
    rect(c, -288, 0, 576, 140, accent)
    for i in range(36):
        a = (angle + i * pi / 18) % (2 * pi)
        b = min(a + pi / 18, pi)
        if a >= pi:
            continue

        def edge(t, dy):
            return (288 * cos(t), 117 * sin(t) + dy)

        polygon(
            c,
            [edge(a, 14), edge(b, 14), edge((a + b) / 2, 133)],
            INK if i % 2 else WHITE,
        )
    for i in range(12):
        a = (angle + i * pi / 6) % (2 * pi)
        if a > pi:
            continue
        x = 294 * cos(a)
        y = 124 * sin(a)
        rect(c, x - 12, y, 24, 172, INK, 9)
        rect(c, x - 5, y + 14, 10, 149, CREAM, 5)
        rect(c, x - 17, y + 63, 34, 56, INK, 9)
        rect(c, x - 10, y + 71, 20, 39, MUTED, 3)
        rect(c, x - 6, y + 73, 6, 31, WHITE, 3)
    oval(c, 0, 14, 310, 141, INK)
    oval(c, 0, 1, 310, 141, CREAM)
    oval(c, 0, 1, 310, 141, INK, 8)
    oval(c, 0, 0, 284, 118, INK)
    oval(c, 0, 0, 274, 109, WHITE)
    for i in range(12):
        a = angle + i * pi / 6
        oval(c, 297 * cos(a), 129 * sin(a), 8, 5, INK)


def stick(c, side, strike):
    # Pivot outside the drum. The tip lands on the downstroke of its assigned beat.
    c.save()
    c.translate(side * 420, -278)
    c.scale(-side, 1)
    c.rotate(12 + 27.46 * strike)
    c.scale(0.91 + 0.09 * strike, 1)
    polygon(c, [(0, -20), (390, -11), (420, -6), (420, 6), (390, 11), (0, 20)], INK, 10)
    polygon(c, [(0, -20), (390, -11), (420, -6), (420, 6), (390, 11), (0, 20)], GOLD)
    rect(c, 8, -11, 328, 5, WHITE, 2)
    for i in range(4):
        rect(c, 24 + i * 19, -18, 8, 36, INK)
    oval(c, 427, 0, 24, 14, INK)
    oval(c, 427, 0, 19, 9, CREAM)
    c.restore()


def drum(c, time, beats, accent):
    # Each animated stroke is the same event that starts the snare sample.
    local = time % 2
    contact = [(beat - 1) * 0.5 for beat in beats]
    age = min((local - t for t in contact if local >= t), default=1)
    pulse = exp(-9 * age)
    bounce = sin(36 * age) * pulse
    c.save()
    c.translate(0, 11 * bounce)
    shell(c, accent, time * 0.34)
    if age < 0.48:
        side = -1 if local < 1 else 1
        for i in range(3):
            r = age * 500 - i * 41
            if 0 < r < 170:
                oval(c, side * 91, -3, r, r * 0.43, accent, 8 * (1 - r / 170))
        c.save()
        c.translate(side * 90, -6)
        burst(c, 82 * pulse, RED, 10)
        c.restore()
        for i in range(11):
            a = pi * (0.1 + 0.08 * i)
            r = 80 + 510 * age
            disc(
                c,
                side * 92 + r * cos(a),
                -r * sin(a),
                10 * (1 - age / 0.48),
                GOLD if i % 2 else accent,
            )
    c.restore()
    for side, beat in ((-1, 2), (1, 4)):
        delta = local - (beat - 1) * 0.5
        travel = (
            max(0, 1 - abs(delta) / (0.14 if delta < 0 else 0.27))
            if beat in beats
            else 0
        )
        stick(c, side, travel**1.6)


def pads(c, take, time, portrait):
    beat = int(time * 2) % 4 + 1
    phase = (time * 2) % 1
    for i in range(4):
        hot = beat == i + 1
        loaded = i + 1 in take.beats
        color = (MINT if i == 1 else GOLD) if loaded else NIGHT
        ink = INK if loaded else CREAM
        x = 184 + 166 * (i % 2) if portrait else -399 + i * 204
        y = -156 + 163 * (i // 2) if portrait else 319
        w = 150 if portrait else 186
        rect(c, x, y, w, 145, INK, 19)
        dy = 10 * exp(-7 * phase) if hot else 0
        rect(c, x + 5, y + 5 + dy, w - 10, 122, color, 14)
        if hot:
            c.drawRoundRect(
                skia.Rect.MakeXYWH(x - 3, y - 4, w + 6, 148), 19, 19, paint(WHITE, 6)
            )
            rect(c, x + 20, y + 16 + dy, w - 40, 6, ink, 3)
        text(c, x + w / 2, y + 78 + dy, str(i + 1), 58, ink, "title", align=0.5)
        text(
            c,
            x + w / 2,
            y + 113 + dy,
            "Snare" if loaded else "·",
            29,
            ink,
            "mono",
            align=0.5,
        )


def stage(c, take, time, portrait, sleeve, accent, level):
    c.save()
    x, y, w, h = (0, 236, 1080, 442) if portrait else (956, 0, 964, 1080)
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    rect(c, x, y, w, h, sleeve)
    c.translate(x + w / 2, y + h / 2)
    c.save()
    c.translate(-182 if portrait else 0, 8 if portrait else -21)
    scale = 0.66 if portrait else 1
    c.scale(scale, scale)
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(-580, -375, 1160, 705))
    c.rotate(time * 9)
    for k in range(40):
        c.rotate(9)
        v = level[k % 20].mean()
        rect(c, -6, 170, 12, 196 + 150 * v, 0x50FFF5DC, 6)
        disc(c, 0, 380 + 150 * v, 6, accent)
    c.restore()
    drum(c, time, take.beats, accent)
    c.restore()
    if not portrait:
        ink = INK if sleeve == GOLD else CREAM
        text(c, -398, -428, "Snare", 48, ink, "title")
        text(c, 398, -428, "4/4  •  120 BPM", 31, ink, "mono", align=1)
        c.drawLine(-398, -397, 398, -397, paint(ink, 3))
    pads(c, take, time, portrait)
    c.restore()


def picture(takes, frame, portrait, level):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    take = takes[frame // (BARS * 2 * FPS)]
    first, second, caption, page, sleeve, accent = SCENES[take.scene]
    ink = CREAM if page == BLUE else INK
    c.clear(page)
    stage(c, take, time, portrait, sleeve, accent, level)
    x, width = (48, 984) if portrait else (54, 848)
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
        f"Python  /  {int(time / 2) + 1:02} of {len(takes) * BARS}",
        28,
        ink,
        "mono",
        align=1,
    )
    c.drawLine(x, 87, x + width, 87, paint(ink, 2))
    heading(c, x, 162 if portrait else 187, width, first, second, 77, ink)
    text(c, x, 216 if portrait else 252, caption, 37, ink, limit=width)
    editor(c, x, 704 if portrait else 297, width, 376 if portrait else 422, take, time)
    ticket(c, x, 1105 if portrait else 774, width, take, time)
    if time > 47.55:
        c.drawColor(
            (int(255 * min(1, (time - 47.55) / 0.43) ** 2) << 24) | (INK & 0xFFFFFF)
        )
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
