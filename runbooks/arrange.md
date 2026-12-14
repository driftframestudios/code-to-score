# Arrange a figure over a steady beat

**Request** — Keep the kick and chords. Move the fourth pluck up to the same pitch as the fifth. Give me both versions.

## Find the right clock

```sh
uv run --locked python -m score.afterglow
uv run --locked python -m score.afterglow --wav Encore
```

Open the printed player and choose **Dance arpeggio**. The full file runs 160 seconds. The second passage begins at 112 seconds. Its local clock reads 8 seconds when the kit comes back. The first pluck of that figure is at 120 seconds on the recording.

## Make an isolated comparison

Run this in a fresh scratch copy with `uv run --locked python compare.py` after saving it as `compare.py`. Each excerpt includes one bar of lead-in. The script uses the same backing and rendering order for both takes. It changes the direct pluck and its echo together.

```python
from pathlib import Path

from score.afterglow import RATE, arrange, render
from score.afterglow_cues import ARPEGGIO
from score.export import publish, wav

# The first dance bar starts at 2:00. Replace the fourth index once.
higher = (*ARPEGGIO[:3], 3, *ARPEGGIO[4:])
for name, pattern in (("written", ARPEGGIO), ("higher", higher)):
    score = arrange(dance={0: pattern})
    take = render(score, "Encore")[118 * RATE:124 * RATE]
    publish(Path(f"rehearsals/{name}.wav"), wav(take))
```

At 2.375 seconds in each clip the fourth note is MIDI 70 or 77. The next attack at 2.500 seconds stays at 77. Its sound can overlap the previous note. Compare the event list to check the pitch and the stereo output to check what a listener hears. Keep the unedited file alongside the variation.

## Arrange a longer answer

Use [Night Train](../scores/night-train.json) as a separate score. Make a new copy. In `platform`, replace the last `closed` with `open` to reverse the order of gate and echo. Parts can be shared. Follow each reference before deciding whether to copy a part or change all its uses.

```sh
uv run --locked python -m score.compose scores/night-train.json --trace
uv run --locked python -m score.compose scores/night-train.json -o rehearsals/train.wav
```

Repeat with the new score and a different output name. The new trace adds a glass note at step 28, seven seconds in. Listen for MIDI 73 there and compare the previous bar against the original. [Audition the palette](../.agents/skills/audition-a-palette/SKILL.md) after the event comparison.

[Other rehearsals](README.md)
