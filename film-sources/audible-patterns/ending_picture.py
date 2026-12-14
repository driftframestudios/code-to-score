"""A moving tape window follows each Python slice, then the two tied clips."""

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
from ending import aligned, cut, query, rank, shared, tape

PINK = 0xFFFF92BA
LIME = 0xFFD8F379
SLATE = 0xFF293356
SILVER = 0xFFCAD4F6
COLORS = {"G": MINT, "B": GOLD, "D": PINK, "E": LIME, "A": VIOLET}
# First phrase, italic phrase, listening cue, paper, machine enamel.
PAGES = {
    "query": ("Where did the", "ending go?", "Listen for D followed by E.", CREAM, RED),
    "source": (
        "Find the",
        "phrase",
        "Start at index 6. Stop just before 10.",
        GOLD,
        BLUE,
    ),
    "split": (
        "Cut every",
        "four notes",
        "The cut at 8 splits G B from D E.",
        MINT,
        BLUE,
    ),
    "missing": (
        "A different",
        "ending",
        "The first clip ends on D. Can you hear it?",
        PINK,
        INK,
    ),
    "slide": (
        "Move by",
        "two notes",
        "Keep four notes in view. Slide the start by two.",
        CREAM,
        BLUE,
    ),
    "found": (
        "One clip",
        "fits",
        "The fourth clip starts at 6 and ends on E.",
        BLUE,
        GOLD,
    ),
    "sets": (
        "Count shared",
        "notes",
        "Sets ignore order. Both clips share all four notes.",
        VIOLET,
        INK,
    ),
    "tie": (
        "Which comes",
        "first?",
        "Python keeps tied clips in their original order.",
        GOLD,
        BLUE,
    ),
    "positions": (
        "Check each",
        "position",
        "zip pairs each note with the target at that position.",
        CREAM,
        RED,
    ),
    "one": (
        "Take the",
        "first clip",
        "Can the second pass recover D E from this list?",
        PINK,
        INK,
    ),
    "two": (
        "Keep",
        "both clips",
        "Now the second pass can choose the rising ending.",
        MINT,
        BLUE,
    ),
    "compare": (
        "Hear the",
        "difference",
        "Same opening. First E D, then D E.",
        BLUE,
        RED,
    ),
    "resolve": (
        "Back to",
        "the tune",
        "The winning clip matches every position.",
        LIME,
        BLUE,
    ),
}


@lru_cache
def code(label):
    if label in ("split", "slide"):
        return getsource(cut).splitlines()[-4:]
    if label == "sets":
        return getsource(shared).splitlines() + ['shared("GBED")', 'shared("GBDE")']
    if label == "positions":
        return getsource(aligned).splitlines() + ['aligned("GBED")', 'aligned("GBDE")']
    if label in ("one", "two"):
        k = 1 if label == "one" else 2
        return [f"pool = ranked[:{k}]", "pick = max(pool, key=aligned)", "print(pick)"]
    return {
        "query": [f'query = "{query}"', "for note in query:", "    print(note)"],
        "source": [f'tape = "{tape}"', "clip = tape[6:10]", "print(clip)"],
        "missing": [
            "chunks = cut(4)",
            "print(query in chunks)",
            "print(chunks[0])",
        ],
        "found": ["overlap = cut(2)", "print(overlap[3])", "print(query in overlap)"],
        "tie": [
            "ranked = sorted(overlap,",
            "                key=shared,",
            "                reverse=True)",
            "print(ranked[:2])",
        ],
        "compare": [
            "for k in (1, 2):",
            "    pool = ranked[:k]",
            "    print(max(pool, key=aligned))",
        ],
        "resolve": [
            "pool = ranked[:2]",
            "pick = max(pool, key=aligned)",
            "print(pick == query)",
        ],
    }[label]


@lru_cache
def readout(label, clip, bar):
    if label in ("split", "slide"):
        hop = 4 if label == "split" else 2
        i = bar * hop
        return f"cut({hop})", f'tape[{i}:{i + 4}]   "{clip}"'
    if label == "sets":
        return "Shared pitches", f'shared("{clip}")  ->  {shared(clip)}'
    if label == "positions":
        return "Matching positions", f'aligned("{clip}")  ->  {aligned(clip)}'
    if label in ("one", "two", "compare"):
        k = {"one": 1, "two": 2, "compare": bar + 1}[label]
        return f"Pool  {rank(cut(2))[:k]}", f'pick  "{clip}"'
    return {
        "query": ("Tune to find", "G   B   D   E"),
        "source": ("Source slice", repr(clip)),
        "missing": (
            "Full tune in chunks?",
            f"{query in cut(4)}     First clip  {clip}",
        ),
        "found": ("Full tune in overlap?", f"{query in cut(2)}      Clip  {clip}"),
        "tie": ("First two results", str(rank(cut(2))[:2])),
        "resolve": ("Exact match?", f"{clip == query}      Clip  {clip}"),
    }[label]


def editor(c, x, y, w, label, clip, bar, elapsed, portrait):
    lines = code(label)
    focus = min(int(elapsed * 1.8), len(lines) - 1)
    if label == "compare":
        focus = min(int((elapsed % 2) * 2.3), len(lines) - 1)
    if label in ("sets", "positions") and elapsed >= 1.2:
        focus = len(lines) - 2 + bar
    height = 340 if portrait else 410
    rect(c, x, y, w, height, INK, 23)
    text(
        c,
        x + 31,
        y + 53,
        "def cut(hop):" if label in ("split", "slide") else "Python",
        32,
        MINT,
        "mono",
    )
    text(c, x + w - 32, y + 53, "Target  G B D E", 31, CREAM, "mono", align=1)
    c.drawLine(x + 30, y + 74, x + w - 30, y + 74, paint(SLATE, 3))
    gap = min(65, (height - 98) / len(lines))
    for j, line in enumerate(lines):
        yy = y + 78 + (height - 78 - gap * len(lines)) / 2 + (j + 0.5) * gap
        if focus == j:
            rect(c, x + 14, yy - gap * 0.48, w - 28, gap * 0.96, SLATE, 8)
            rect(c, x + 14, yy - gap * 0.43, 7, gap * 0.86, GOLD, 4)
        text(
            c, x + 30, yy + 12, line, 37, GOLD if focus == j else WHITE, "mono", w - 60
        )
    title, result = readout(label, clip, bar)
    y += height + 20
    rect(c, x, y, w, 151 if portrait else 183, INK, 22)
    text(c, x + 31, y + (51 if portrait else 62), title, 36, SILVER, "mono", w - 65)
    text(c, x + 31, y + (119 if portrait else 141), result, 51, MINT, "mono", w - 65)


def reel(c, x, y, r, angle, accent):
    c.save()
    c.translate(x, y)
    c.scale(r / 100, r / 100)
    disc(c, 0, 5, 100, INK)
    disc(c, 0, 0, 100, CREAM)
    disc(c, 0, 0, 95, INK)
    disc(c, 0, 0, 83, SLATE)
    c.rotate(angle)
    for j in range(36):
        c.rotate(10)
        c.drawLine(0, -86, 0, -92, paint(GOLD if j % 6 == 0 else SILVER, 3))
    for _ in range(6):
        c.rotate(60)
        disc(c, 0, -53, 26, INK)
        disc(c, 0, -55, 21, accent)
        disc(c, 0, -54, 15, INK)
    disc(c, 0, 0, 25, CREAM)
    disc(c, 0, 0, 17, INK)
    rect(c, -5, -10, 10, 20, accent, 2)
    c.restore()


def transport(c, time, clip, level, compact, color):
    r = 92 if compact else 164
    y = 109 if compact else 211
    left = 128 if compact else 196
    # Tape runs under both spools. Each dash advances toward the take-up reel.
    track = y + r - 6
    rect(c, left, track, 960 - 2 * left, 10, INK)
    for j in range(11):
        x = left + (j + time * 2 % 1) * (960 - 2 * left) / 11
        rect(c, x, track + 2, 12, 5, CREAM, 1)
    reel(c, left, y, r, 85 * time, MINT)
    reel(c, 960 - left, y, r, 115 * time, GOLD)
    w = 374 if compact else 228
    rect(c, 480 - w / 2, y - 68, w, 146, INK, 22)
    text(c, 480, y - 24, "Playing", 32, CREAM, "body", w - 16, 0.5)
    text(c, 480, y + 24, clip, 52, WHITE, "mono", w - 16, 0.5)
    for j, amp in enumerate(level):
        h = 5 + 27 * min(1, amp.mean() * 1.8)
        rect(
            c,
            480 - w / 2 + 15 + j * (w - 30) / 20,
            y + 66 - h,
            (w - 30) / 20 - 3,
            h,
            GOLD if j > 15 else MINT,
            2,
        )
    if not compact:
        for j in range(9):
            for side in (-1, 1):
                x = 480 + side * (17 + 12 * j)
                rect(
                    c,
                    x,
                    50,
                    6,
                    54 + 25 * sin(5 * time + j * 0.7),
                    INK if color in (RED, GOLD) else MINT,
                    3,
                )


def play(c, clip, previous, beat, phase, y, compact):
    height = 103 if compact else 235
    for j, note in enumerate(clip):
        x = 47 + 220 * j
        lift = 18 * exp(-4 * phase) * sin(phase * pi * 2) if j == beat else 0
        top = y - lift
        c.save()
        if beat == 0 and j > 0 and note != previous[j]:
            # Flip only upcoming pitches. The sounding tile always shows its note.
            turn = max(0, min(1, (phase - j * 0.055) * 2.5))
            if turn < 0.5:
                note = previous[j]
            c.translate(0, top + height / 2)
            c.scale(1, abs(cos(pi * turn)))
            c.translate(0, -top - height / 2)
        rect(c, x, top + 8, 205, height, INK, 19)
        rect(c, x, top, 205, height, COLORS[note], 19)
        mid = top + height / 2
        if not compact:
            for k in range(4):
                rect(c, x + 22, top + 13 + 6 * k, 160, 3, INK, 1)
        if j == beat:
            c.save()
            c.translate(x + 102, mid - (8 if not compact else 0))
            c.rotate(phase * 32)
            burst(c, (57 if compact else 86) * (1 - 0.12 * phase), INK, 14)
            c.restore()
            disc(
                c, x + 102, mid - (8 if not compact else 0), 41 if compact else 65, INK
            )
        text(
            c,
            x + 102,
            mid + (25 if compact else 31),
            note,
            67 if compact else 101,
            WHITE if j == beat else INK,
            "title",
            align=0.5,
        )
        if not compact:
            text(
                c,
                x + 103,
                top + height - 16,
                "Match" if note == query[j] else f"Want {query[j]}",
                28,
                INK,
                "mono",
                align=0.5,
            )
        c.restore()


def window(c, label, clip, beat, phase, y, compact, prev):
    left = 48
    unit = 72
    h = 65 if compact else 100
    rect(c, 18, y - 17, 924, h + 89, INK, 20)
    start = tape.index(clip)
    t = min(1, phase * 2.4) if beat == 0 else 1
    pos = start + (prev - start) * (1 - t) ** 3
    for j, n in enumerate(tape):
        x = left + unit * j
        inside = start <= j < start + 4
        color = COLORS[n] if inside else SLATE
        rect(c, x + 3, y, unit - 6, h, color, 9)
        text(
            c,
            x + unit / 2,
            y + h / 2 + 17,
            n,
            46,
            INK if inside else SILVER,
            "mono",
            align=0.5,
        )
        text(c, x + unit / 2, y + h + 48, str(j), 30, CREAM, "mono", align=0.5)
    c.drawRoundRect(
        skia.Rect.MakeXYWH(left + unit * pos - 2, y - 5, unit * 4 + 4, h + 10),
        12,
        12,
        paint(WHITE, 5),
    )
    x = left + unit * (start + beat + 0.5)
    polygon(c, [(x - 13, y - 24), (x + 13, y - 24), (x, y - 5)], GOLD)
    if label in ("source", "split", "missing"):
        for j in (4, 8):
            x = left + j * unit
            rect(c, x - 4, y - 17, 8, h + 35, RED, 4)


def picture(passages, frame, portrait, level):
    w, h = (1080, 1350) if portrait else (1920, 1080)
    surface = skia.Surface(w, h)
    c = surface.getCanvas()
    time = frame / FPS
    bar = frame // (2 * FPS)
    elapsed = time
    prev = passages[0].bars[0]
    for passage in passages:
        if bar < len(passage.bars):
            break
        bar -= len(passage.bars)
        elapsed -= len(passage.bars) * 2
        prev = passage.bars[-1]
    if bar:
        prev = passage.bars[bar - 1]
    label = passage.label
    clip = passage.bars[bar]
    beat = int(time * 2) % 4
    phase = time * 2 % 1
    a, b, caption, paper, enamel = PAGES[label]
    ink = CREAM if paper == BLUE else INK
    c.clear(paper)
    x, width = (43, 994) if portrait else (54, 843)
    for j, color in enumerate((RED, GOLD, MINT, BLUE)):
        rect(
            c,
            x + 22 * (j % 2),
            21 + 22 * (j // 2),
            20,
            20,
            color if color != paper else ink,
            8 if j in (0, 3) else 2,
        )
    text(c, x + 59, 56, "Audible Patterns", 32, ink, "title")
    text(c, x + width, 56, "Python  /  Retrieval", 29, ink, "mono", align=1)
    c.drawLine(x, 76, x + width, 76, paint(ink, 2))
    heading(c, x, 150 if portrait else 184, width, a, b, 76, ink)
    text(c, x, 201 if portrait else 249, caption, 36, ink, limit=width)
    editor(c, x, 790 if portrait else 305, width, label, clip, bar, elapsed, portrait)
    total_bars = sum(len(p.bars) for p in passages)
    if not portrait:
        for j in range(total_bars):
            rect(
                c,
                x + j * 28,
                986,
                23,
                20 if j != int(time / 2) else 38,
                ink if j <= int(time / 2) else (SILVER if paper != BLUE else VIOLET),
                5,
            )
    c.save()
    if portrait:
        rect(c, 0, 228, 1080, 541, enamel)
        c.translate(60, 226)
    else:
        rect(c, 950, 0, 970, 1080, enamel)
        c.translate(955, 20)
    transport(c, time, clip, level, portrait, enamel)
    play(c, clip, prev, beat, phase, 237 if portrait else 449, portrait)
    window(
        c,
        label,
        clip,
        beat,
        phase,
        390 if portrait else 807,
        portrait,
        tape.index(prev),
    )
    c.restore()
    fade = time - total_bars * 2 + 0.5
    if fade > 0:
        c.drawColor((int(255 * min(1, fade / 0.47) ** 2) << 24) | (INK & 0xFFFFFF))
    return Image.fromarray(
        surface.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
    ).convert("RGB")
