"""Follow the actual Python source, player and fixed drum grid."""

import inspect
import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from lesson import BPM, SCENES, STEP_FRAMES, STEPS_PER_BAR

INK = "#131C36"
PAPER = "#FAF4E3"
MINT = "#57E2C6"
CORAL = "#FF7357"
YELLOW = "#FFCE42"
BLUE = "#2348D6"
COLORS = (MINT, YELLOW, CORAL, MINT)
NAMES = ("C", "C#", "D", "D#", "E", "E#", "F#", "G", "G#", "A", "A#", "B")
FACES = {
    "bold": ("/System/Library/Fonts/Avenir Next.ttc", 0, "DejaVuSans-Bold.ttf"),
    "plain": ("/System/Library/Fonts/Avenir Next.ttc", 5, "DejaVuSans.ttf"),
    "mono": ("/System/Library/Fonts/Menlo.ttc", 0, "DejaVuSansMono.ttf"),
}


@lru_cache(maxsize=96)
def font(face, size):
    path, index, fallback = FACES[face]
    try:
        return ImageFont.truetype(path, size, index=index)
    except OSError:
        return ImageFont.truetype(fallback, size)


@lru_cache
def source(action):
    return inspect.getsource(action).strip().splitlines()


def picture(cues, frame, portrait):
    step, sub = divmod(frame, STEP_FRAMES)
    cue = cues[step]
    phase = sub / STEP_FRAMES
    section = SCENES.index(cue.scene)
    accent = COLORS[section]
    width, height = (1080, 1350) if portrait else (1600, 900)
    image = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(image)

    def label(x, y, text, size, color=INK, face="bold", anchor="lm", limit=None):
        while limit and font(face, size).getlength(text) > limit:
            size -= 1
        draw.text((x, y), text, fill=color, font=font(face, size), anchor=anchor)

    def box(x, y, w, h, fill, r=18):
        draw.rounded_rectangle((x, y, x + w, y + h), radius=r, fill=fill)

    # Letterpress masthead and a progress strip with one segment per scene.
    for i, color in enumerate((BLUE, CORAL, INK, MINT)):
        x = 52 + 24 * (i % 2)
        y = 38 + 24 * (i // 2)
        box(x, y, 21, 21, color, 10 if i in (0, 3) else 3)
    label(114, 61, "Audible Patterns", 33)
    label(width - 52, 61, "01   /   One note early", 26, face="mono", anchor="rm")
    draw.line((52, 108, width - 52, 108), fill=INK, width=2)
    label(48, 185, cue.scene.title, 83, limit=width - 105)
    label(52, 264, cue.scene.caption, 39, face="plain", limit=width - 110)

    def code(x, y, w, h):
        box(x, y, w, h, INK, 28)
        label(x + 32, y + 46, "lesson.py", 27, MINT, "mono")
        label(
            x + w - 32,
            y + 46,
            f"player[{cue.index}] → {cue.pitch}",
            24,
            PAPER,
            "mono",
            "rm",
        )
        draw.line((x + 30, y + 88, x + w - 30, y + 88), fill="#49516A", width=2)
        lines = source(cue.scene.action)
        spacing = (h - 126) // 6
        focus = len(lines) - 2
        # Slide from the previous block while the next take starts.
        travel = max(0, 1 - (cue.local + phase) / 1.6) ** 3
        offset = round(46 * travel)
        # Dwell on the operation. Highlighting denotes the edit, not a debugger.
        for i, line in enumerate(lines):
            cy = y + 115 + spacing * (i + 0.5)
            active = i == focus
            if active:
                box(x + 19, cy - spacing * 0.48, w - 38, spacing * 0.96, accent, 9)
            label(
                x + 36,
                cy,
                ">" if active else "·",
                30,
                INK if active else "#677392",
                "mono",
            )
            label(
                x + 76 + offset,
                cy,
                line,
                39 if portrait else 35,
                INK if active else PAPER,
                "mono",
                limit=w - 104 - offset,
            )

    def player(x, y, w, h):
        box(x, y, w, h, BLUE, 28)
        label(x + 32, y + 46, f"Player   /   {len(cue.notes)} notes", 32, PAPER)
        label(x + w - 32, y + 46, f"{BPM} BPM", 25, PAPER, "mono", "rm")
        origin = x + 30
        stride = (w - 60) / 8
        base = y + h - 192
        # A moving arch follows the note height. The eighth slot stays empty after pop.
        for i in range(8):
            px = origin + stride * i
            if i >= len(cue.notes):
                for dy in range(12, 99, 18):
                    draw.line(
                        (px + stride / 2, base - dy, px + stride / 2, base - dy - 6),
                        fill=PAPER,
                        width=3,
                    )
                continue
            pitch = cue.notes[i]
            span = max(1, max(cue.notes) - min(cue.notes))
            lift = (pitch - min(cue.notes)) / span
            active = i == cue.index
            bounce = math.sin(phase * math.pi) * 15 if active else 0
            top = base - 116 - (h - 439) * lift - bounce
            fill = accent if active else PAPER
            box(px + 4, top, stride - 8, base - top, fill, 18)
            cx = px + stride / 2
            if active:
                draw.ellipse((cx - 11, top + 14, cx + 11, top + 36), fill=INK)
            else:
                draw.ellipse((cx - 7, top + 18, cx + 7, top + 32), outline=INK, width=2)
            label(cx, base - 40, NAMES[pitch % 12], 31, INK, "mono", "mm")
        label(origin, base + 56, "Drums   /   4 beats", 30, PAPER)
        label(x + w - 32, base + 56, f"Bar {step // 8 + 1:02}", 24, PAPER, "mono", "rm")
        for i in range(8):
            px = origin + stride * i
            lit = step % 8 == i
            box(px + 4, base + 99, stride - 8, 56, YELLOW if lit else INK, 12)
            label(
                px + stride / 2,
                base + 127,
                str(i // 2 + 1) if i % 2 == 0 else "+",
                28,
                INK if lit else PAPER,
                "mono",
                "mm",
            )

        # A moving underline also identifies the current pulse in monochrome.
        marker = origin + stride * (step % 8 + phase)
        draw.line(
            (marker, base + 165, marker + stride / STEP_FRAMES, base + 165),
            fill=PAPER,
            width=5,
        )

    if portrait:
        code(48, 316, 984, 436)
        player(48, 775, 984, 490)
    else:
        code(48, 328, 713, 486)
        player(785, 328, 767, 486)
    x = 52
    for i, scene in enumerate(SCENES):
        w = (width - 128) * scene.bars * STEPS_PER_BAR / len(cues)
        box(x, height - 52, w, 10, "#D9D3C5", 4)
        if i <= section:
            progress = (
                1 if i < section else (cue.local + phase) / (scene.bars * STEPS_PER_BAR)
            )
            box(x, height - 52, max(2, w * progress), 10, BLUE, 4)
        x += w + 8
    return image
