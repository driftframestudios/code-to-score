# Glyphs & Grooves

Write a pattern with emoji and use the same beats to cut a film. Open **Glyphs & Grooves** in the studio, or run `uv run --locked python -m score.glyphs` and open the printed link for the standalone instrument.

## Build a loop

Press the pads or paste `❤️‍🔥 ⏸️ 🎸` and choose **Apply**. Press **Play**. The heart plays an octave, the rest leaves a beat open and the guitar takes the third beat. This pattern repeats across bar lines. At the start of bar two the symbol is a rest.

**Solo the symbols** isolates your part. **Quick mix** changes the backing and reply. The player queues edits at a bar boundary and lets ringing notes finish. The floating record in the full studio carries the stereo loop or its rhythm into Free Play.

## Compare two uses of AI

- **Read an image.** Choose 💥 under **What does a model see?** ResNet-50 returned *Wall clock* against a light background and *Magnetic compass* against a dark one. These are recorded top scores from one pair of 224 × 224 pixel images per symbol, drawn in Apple Color Emoji at 160 px. A classifier can miss the intended meaning even with a high score. A lookup table gives 💥 its three-note burst every time.
- **Arrange a reply.** With a connected model, the AI button sends a description built from sound names, the Afterglow palette and the rhythm of the first bar with an active symbol. The editor keeps your text and recording on your device. The model can choose one permitted harmony, groove, reply rhythm and note order. The player checks all four choices before scheduling the mix. **Cancel** discards a pending request. Compare the new take with **Previous mix**. **Quick mix** works offline.

## Cut to the audio clock

Choose **Save WAV** and **Save cues · JSON** with the same settings. Both files capture one complete pass of the selected pattern, even during a queued edit. Place the audio at frame zero in a 24 fps timeline. Read the cue sheet with Python to find each guitar entrance.

```python
import json
from pathlib import Path

sheet = json.loads(Path("glyphs-and-grooves.json").read_text(encoding="utf-8"))
for cue in sheet["cues"]:
    if cue["glyph"] == "🎸":
        print(cue["frame"], cue["sample"], cue["chord"])
```

The three-symbol example gives its first guitar cue at frame 24, sample 48,000. Each beat spans 12 frames or 24,000 stereo sample positions. The 32 cues cover eight bars. A renderer can use each cue’s `color` and `glyph` to change the picture. For finer detail, `events` lists every scheduled attack with its sample position, voice key and left and right gains, including the backing. The WAV lasts 16 seconds and carries the previous pass’s release tails through the first beat.

## Predict a change

In a scratch copy of [glyphs.py](glyphs.py), remove `"⏸️",` from the example’s `keys` tuple. Predict when the guitar first plays. Run the check and compare the expected and actual rows. Restore the rest and run it again.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_glyphs.py -v
```

The guitar moves from sample 48,000 to sample 24,000. The browser groups the joined heart and flame into one symbol before looking up the timing plan. Python schedules that symbol as one beat.
