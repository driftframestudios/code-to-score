"""The cassette and six-slot sequencer always play the accepted snapshot."""

from functools import lru_cache
from inspect import getsource
from math import exp, pi, sin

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
    disc,
    font,
    heading,
    paint,
    polygon,
    rect,
    text,
)
from hit_picture import MUTED, NIGHT, PINK
from order_picture import CORAL, PLUM, TEAL
from revisions import BAR, SCENE, SLOTS, STEP, Deck, Take, reapply, save

WINE = 0xFF802A50
BUTTER = 0xFFFFE490
TITLES = {
    "open": (
        "Who edited",
        "the old take?",
        "Two editors share a bass line and a melody.",
        CREAM,
        PLUM,
    ),
    "read": ("One take,", "two editors", "A and B both open revision 1.", MINT, TEAL),
    "bass": (
        "A adds",
        "a bass reply",
        "A picks slots 4 and 6. The saved bass still plays once.",
        GOLD,
        BLUE,
    ),
    "accept": (
        "Hear the",
        "new bass",
        "A saves revision 2. Listen for the two extra notes.",
        CREAM,
        WINE,
    ),
    "old": (
        "B edits",
        "the melody",
        "B adds slot 3 to a draft that still has the old bass.",
        PINK,
        PLUM,
    ),
    "lost": (
        "The bass",
        "drops out",
        "B saves the whole draft. A’s two notes disappear.",
        GOLD,
        WINE,
    ),
    "why": (
        "A newer number,",
        "older bass",
        "Revision 3 carries the bass from revision 1.",
        CREAM,
        BLUE,
    ),
    "reset": (
        "Optimistic",
        "concurrency",
        "Replay from A’s take. Check B’s version at save time.",
        MINT,
        PLUM,
    ),
    "lock": (
        "Check and save",
        "together",
        "One lock covers the comparison and the write.",
        CREAM,
        TEAL,
    ),
    "reject": (
        "The save",
        "stops",
        "B’s revision is out of date. A’s bass keeps playing.",
        PINK,
        WINE,
    ),
    "check": (
        "Did A change",
        "the melody?",
        "The melody matches B’s starting point.",
        GOLD,
        BLUE,
    ),
    "reapply": (
        "Carry over",
        "just the melody",
        "Keep A’s bass. Apply B’s change to revision 2.",
        MINT,
        TEAL,
    ),
    "together": ("Both edits", "play", "Revision 3 fills all six slots.", CREAM, PLUM),
    "again": (
        "Try the",
        "same draft",
        "Revision 3 is ahead of the retry from revision 2.",
        GOLD,
        WINE,
    ),
    "final": ("Two edits,", "one take", "A’s bass answers B’s melody.", PINK, BLUE),
}

# Each panel continues the session. The complete lock and retry functions come
# from the same source that produced the recorded takes.
PANELS = {
    "open": ("from dataclasses import dataclass\n" + getsource(Take), 3),
    "read": ("first = Take(1, (1,), (2, 5))\na = b = first\nprint(a.rev, b.rev)", 1),
    "bass": (
        "from dataclasses import replace\na = replace(a, bass=(1, 4, 6))\nprint(a.bass)",
        1,
    ),
    "accept": ("second = replace(a, rev=2)\nprint(second.bass)", 0),
    "old": ("b = replace(b, lead=(2, 3, 5))\nprint(b.rev)\nprint(b.bass)", 0),
    "lost": ("lost = replace(b,\n    rev=second.rev + 1)\nprint(lost.bass)", 0),
    "why": ("print(second.bass)\nprint(lost.bass)\nprint(lost.bass == first.bass)", 2),
    "reset": (
        "from threading import Lock\n" + getsource(Deck) + "deck = Deck(second)",
        -1,
    ),
    "lock": (getsource(save), 2),
    "reject": (
        "print(b.rev, deck.live.rev)\nprint(save(deck, b))\nprint(deck.live.bass)",
        1,
    ),
    "check": (
        "latest = deck.live\nprint(latest.lead)\nprint(first.lead)\nprint(latest.lead == first.lead)",
        3,
    ),
    "reapply": (getsource(reapply) + "\nretry = reapply(first, latest, b)", 3),
    "together": ("print(save(deck, retry))\nprint(deck.live.rev)", 0),
    "again": ("print(retry.rev, deck.live.rev)\nprint(save(deck, retry))", 1),
    "final": ("print(deck.live.bass)\nprint(deck.live.lead)", 0),
}


def labels(s, original):
    live = s.live
    draft = s.draft
    if s.saved is not None:
        return ("save()", str(s.saved), "Live revision", str(live.rev))
    if s.name == "check":
        return ("Original lead", str(original.lead), "Current lead", str(live.lead))
    if s.name in ("open", "final"):
        return ("Bass", str(live.bass), "Melody", str(live.lead))
    if s.name == "read":
        return ("A opened", f"rev {live.rev}", "B opened", f"rev {draft.rev}")
    if s.name in ("reset", "lock"):
        return ("Draft revision", str(draft.rev), "Live revision", str(live.rev))
    if s.name == "reapply":
        return ("Retry bass", str(draft.bass), "Retry lead", str(draft.lead))
    if s.name == "old":
        return ("B’s revision", str(draft.rev), "Live revision", str(live.rev))
    if s.name == "why":
        return ("B’s old bass", str(draft.bass), "Saved bass", str(live.bass))
    return ("Draft bass", str(draft.bass), "Saved bass", str(live.bass))


@lru_cache(maxsize=128)
def code_size(source, width, maximum):
    """Fit the whole panel together so Python indent levels stay aligned."""
    size = maximum
    while size > 1 and any(
        font("mono", size).measureText(line) > width for line in source.splitlines()
    ):
        size -= 1
    return size


def editor(c, s, i, total, portrait, elapsed, original):
    a, b, hint, paper, enamel = TITLES[s.name]
    c.clear(paper)
    x, w = (38, 1004) if portrait else (47, 866)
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
    text(c, x + w, 56, "Python  /  Revisions", 29, INK, "mono", align=1)
    c.drawLine(x, 76, x + w, 76, paint(INK, 2))
    heading(c, x, 150 if portrait else 177, w, a, b, 76, INK)
    text(c, x, 198 if portrait else 241, hint, 37, INK, limit=w)
    y, h = (220, 348) if portrait else (276, 444)
    rect(c, x, y, w, h, INK, 25)
    source, focus = PANELS[s.name]
    lines = source.splitlines()
    if s.name == "lock" and elapsed >= SCENE / 2:
        focus = 3
    if s.name == "final" and elapsed >= SCENE / 2:
        focus = 1
    if s.name == "open" and elapsed >= SCENE / 3:
        focus = 4 + (elapsed >= 2 * SCENE / 3)
    step = min(71, (h - 30) / len(lines))
    size = code_size(source, w - 46, min(46, int(0.78 * step)))
    for j, line in enumerate(lines):
        cy = y + h / 2 + step * (j - (len(lines) - 1) / 2)
        hot = j == focus % len(lines)
        if hot:
            rect(c, x + 12, cy - step * 0.48, w - 24, step * 0.96, GOLD, 9)
        text(
            c,
            x + 23,
            cy + 12,
            line,
            size,
            INK if hot else WHITE,
            "mono",
        )
    lab = labels(s, original)
    yy, hh = (582, 118) if portrait else (741, 207)
    for k in (0, 1):
        left = x + k * (w / 2 + 8)
        rect(c, left, yy, w / 2 - 8, hh, INK, 20)
        label = lab[2 * k]
        ink = (
            (MINT, PINK)[k]
            if s.name in ("open", "final", "reapply")
            else (PINK, MINT)[k]
        )
        text(
            c,
            left + 23,
            yy + hh * 0.34,
            label,
            32 if portrait else 36,
            ink,
            "mono",
            w / 2 - 55,
        )
        text(
            c,
            left + 23,
            yy + hh * 0.8,
            lab[2 * k + 1],
            44 if portrait else 54,
            WHITE,
            "mono",
            w / 2 - 55,
        )
    if not portrait:
        for n in range(total):
            rect(
                c,
                x + n * w / total,
                1007,
                w / total - 8,
                29 if n == i else 14,
                INK if n <= i else 0x4610162C,
                5,
            )
    return enamel


def spool(c, x, angle, radius, accent, pulse):
    c.save()
    c.translate(x, 236)
    disc(c, 0, 0, 137, INK)
    disc(c, 0, 0, 132, CREAM, 4)
    disc(c, 0, 0, radius, 0xFF623640)
    for r in range(76, int(radius), 6):
        disc(c, 0, 0, r, 0xFF361F32, 2)
    c.rotate(angle)
    for j in range(12):
        c.rotate(30)
        rect(c, -4, 116, 8, 11, CREAM, 3)
    disc(c, 0, 0, 83 + 6 * pulse, accent)
    disc(c, 0, 0, 74, INK)
    for j in range(6):
        c.rotate(60)
        c.drawOval(
            skia.Rect.MakeXYWH(-16, 13, 32, 56), paint((accent, GOLD, CREAM)[j % 3])
        )
    disc(c, 0, 0, 26, CREAM)
    disc(c, 0, 0, 16, INK)
    c.restore()


def cassette(c, s, ms, levels, total):
    now = ms % BAR
    slot = now // STEP + 1
    impact = exp(-(now % STEP) / 117)
    bass, lead = s.live.bass, s.live.lead
    progress = ms / total
    rect(c, 0, 11, 850, 492, INK, 42)
    rect(c, 0, 0, 850, 490, CREAM, 42)
    rect(c, 12, 12, 826, 466, INK, 35)
    rect(c, 24, 24, 802, 368, BUTTER, 27)
    rect(c, 43, 43, 764, 51, INK, 13)
    text(c, 64, 80, "Velvet", 36, CREAM, "italic")
    text(c, 426, 80, f"Playing revision {s.live.rev}", 33, WHITE, "mono", align=0.5)
    text(c, 785, 80, "6/8", 32, MINT, "mono", align=1)
    for j, col in enumerate((CORAL, PINK, PLUM, BLUE, TEAL, MINT)):
        rect(c, 24, 146 + j * 29, 802, 29, col)
    rect(c, 86, 166, 678, 139, INK, 62)
    for j in range(14):
        height = 10 + 105 * float(max(levels[-j - 1]))
        rect(
            c,
            330 + 14 * j,
            236 - height / 2,
            9,
            height,
            (MINT, GOLD, CORAL)[min(2, int(height / 33))],
            5,
        )
    for side in (0, 1):
        r = 120 - 29 * (progress if not side else 1 - progress)
        turn = ms / 1000 * (116 + 22 * (progress if not side else 1 - progress))
        spool(
            c,
            (195, 655)[side],
            turn,
            r,
            (MINT, PINK)[side],
            impact if slot in (bass, lead)[side] else 0,
        )
    polygon(c, [(175, 484), (214, 400), (636, 400), (675, 484)], 0xFF303E53)
    for x in (53, 797):
        disc(c, x, 441, 18, CREAM)
        disc(c, x, 441, 12, INK)
        c.save()
        c.translate(x, 441)
        c.rotate(-ms * 0.36)
        rect(c, -8, -2, 16, 4, CREAM)
        c.restore()
    for j in range(6):
        pos = 267 + j * 62 + (12 if j >= 3 else 0)
        rect(c, pos - 22, 421, 44, 36, GOLD if j + 1 == slot else INK, 8)
        text(
            c,
            pos,
            449,
            str(j + 1),
            28,
            INK if j + 1 == slot else WHITE,
            "mono",
            align=0.5,
        )


def tracks(c, s, ms):
    slot = ms % BAR // STEP + 1
    rect(c, 0, 0, 904, 296, INK, 27)
    for j in SLOTS:
        x = 244 + (j - 1) * 114 + (26 if j > 3 else 0)
        active = slot == j
        text(c, x, 48, str(j), 35, GOLD if active else CREAM, "mono", align=0.5)
        for k, notes in enumerate((s.live.bass, s.live.lead)):
            y = 111 + 105 * k
            hit = j in notes
            hue = (MINT, PINK)[k]
            if j == 1:
                text(c, 26, y + 12, ("Bass", "Melody")[k], 37, hue, "title", 151)
            rect(c, x - 50, y - 43, 100, 86, hue if hit else NIGHT, 15)
            if active:
                c.drawRoundRect(
                    skia.Rect.MakeXYWH(x - 51, y - 44, 102, 88), 16, 16, paint(WHITE, 5)
                )
            if hit:
                pulse = exp(-(ms % STEP) / 91) if active else 0
                c.save()
                c.translate(x, y)
                c.scale(1 + 0.23 * pulse, 1 + 0.23 * pulse)
                if k:
                    for _ in range(6):
                        c.rotate(60)
                        rect(c, -6, 1, 12, 25, INK, 6)
                    disc(c, 0, 0, 6, GOLD if active else PINK)
                else:
                    disc(c, 0, 0, 24, INK)
                    disc(c, 0, 0, 11, GOLD if active else MINT)
                c.restore()
            else:
                disc(c, x, y, 6, MUTED)
    c.drawLine(543, 25, 543, 268, paint(MUTED, 3))


def meter(c, x, ms, slots, ink):
    # The columns trace recent triggers, independent of accompaniment loudness.
    rect(c, x - 88, 757, 176, 249, INK, 34)
    for j in range(5):
        age = min((ms - (slot - 1) * STEP - 24 * j) % BAR for slot in slots)
        strength = exp(-age / 175)
        for k in range(9):
            on = k < strength * 9
            rect(
                c,
                x - 66 + j * 28,
                961 - 22 * k,
                21,
                15,
                (GOLD if k > 6 else ink) if on else NIGHT,
                4,
            )


def picture(scenes, frame, portrait, levels):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    ms = frame * 1000 // FPS
    i, elapsed = divmod(ms, SCENE)
    scene = scenes[i]
    enamel = editor(c, scene, i, len(scenes), portrait, elapsed, scenes[0].live)
    if portrait:
        rect(c, 0, 715, w, 635, enamel)
        c.save()
        meter(c, 151, ms, scene.live.bass, MINT)
        meter(c, 929, ms, scene.live.lead, PINK)
        c.translate(285, 733)
        c.scale(0.60, 0.60)
    else:
        rect(c, 956, 0, 964, h, enamel)
        c.save()
        c.translate(1012, 91)
    if i and scene.live != scenes[i - 1].live and elapsed < 560:
        # Seat the new tape while the sequencer keeps the exact attack time.
        fraction = elapsed / 560
        bend = sin(pi * fraction) * exp(-3 * fraction)
        c.translate(425, 245)
        c.rotate(3 * bend)
        c.scale(1 - 0.16 * bend, 1 - 0.16 * bend)
        c.translate(-425, -245)
    cassette(c, scene, ms, levels, len(scenes) * SCENE)
    c.restore()
    if portrait:
        c.translate(111, 1050)
        c.scale(0.95, 0.95)
    else:
        text(c, 1000, 691, "Saved pattern", 42, WHITE, "title")
        text(c, 1872, 691, "3 + 3", 36, WHITE, "mono", align=1)
        c.translate(986, 726)
    tracks(c, scene, ms)
    remaining = len(scenes) * SCENE - ms
    if remaining < 200:
        c.drawColor((int(255 * (1 - remaining / 200) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
