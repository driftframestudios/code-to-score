# Render a film interlude

Use Python and NumPy to turn timed cues into a full score or a film excerpt. Start with **Follow the Beat** to hear the same backing under different answering voices. From the repository root, run

```sh
uv run --locked python -m tools.bumpers follow-the-beat
```

Open `rehearsals/bumpers/01-follow-the-beat.wav`. The cue runs eight bars at 120 BPM in 4/4. Listen for the answering part at 8.125 seconds and the return to D at 14 seconds.

## Export the film excerpts

To render the complete set with its individual cuts, run

```sh
uv run --locked python -m tools.bumpers all --cuts --out rehearsals/film-cuts
```

The renderer preserves existing files. For a second take, add `--out rehearsals/alternate`. Each folder holds stereo 48 kHz WAVs. Each excerpt has a suffix that gives its start time in the film. For example, `01-follow-the-beat-28s.wav` uses four seconds of music starting four seconds into the cue. The renderer includes the notes still ringing from the previous bars, then applies the film gain and fades. The browser performances between excerpts belong to the live studio.

### Find a cue

| Cue | Lead | Answer | Film starts (seconds) |
| --- | --- | --- | --- |
| `follow-the-beat` | Gaze | Silk | 0, 28, 40 |
| `make-it-yours` | Hollow | Finger | 32 |
| `two-slots` | Finger | Silk | 0, 28 |
| `neon-rain` | Chime | Finger | 12, 40 |
| `one-millisecond` | Electric | Silk | 0, 24, 32 |
| `the-missing-pluck` | Silk | Finger | 4, 16, 40 |
| `twice-the-input` | Ember | Silk | 0, 32 |
| `measure-the-music` | Finger | Finger | 0, 10, 28, 40 |
| `the-score-is-the-camera` | Chime | Silk | 4, 12, 26, 28 |

## Change one part

For a listening comparison, change the answering voice from Silk to Hollow. Run this in a Python session from the repository root. The first eight seconds should match exactly.

```python
from dataclasses import replace
from pathlib import Path
from score.afterglow_voices import RATE
from tools.scores import save_new
from tools.bumpers.cues import CUES
from tools.bumpers.render import render

cue = CUES["follow-the-beat"]
original = render(cue)
alternate = render(replace(cue, answer="hollow"))
assert (original[: 8 * RATE] == alternate[: 8 * RATE]).all()
save_new(Path("rehearsals/bumpers/hollow.wav"), alternate.astype(float))
```

### Check the timing and output

[The score](cues.py) gives the bass and four keyboard notes as MIDI numbers. Each `Cue` sets the chords, voices and timing. Lead and kick offsets use seconds within a two-second bar. Keep the cue number fixed to reuse the same noise seed. A `Cut` gives the film start, source start and length in seconds.

[The renderer](render.py) combines [Second Wind voices](../../score/second_wind_voices.py) with the [shared rhythm section](../scores/palette.py). To compare changes with a collaborator, share the cue name, the field you changed and the first beat you expect to hear it. Keep the WAV files under `rehearsals/`.

Run `uv run --locked python -B -m doctest tools/bumpers/cues.py` to check the chord order. In a scratch copy, replace the first chord in `follow-the-beat` with `G`. The example should flag bars 1, 5 and 8. Restore the D to recover the original.
