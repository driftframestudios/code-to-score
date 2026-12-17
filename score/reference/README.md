# Rehearse One note early

Compare assigning a new list with editing the list a player already holds. Use the fixed drum pulse to mark the first note that changes. The player uses [the original Python lesson and stereo mix](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/84e2493842a883d54a33909728300f8b938a4bbc/audible-patterns) from Audible Patterns by Driftframe Studios.

To reuse a rhythm in a song, open the [Free Play gallery](../freeplay.md#play-the-drawings) and choose [Arrangement](../freeplay.md#arrangement). The reference here preserves the original listening comparison.

## Repeat the comparison

Use [uv](https://docs.astral.sh/uv/) from the repository root. The first run prepares Python 3.12 and the locked dependencies. For the trace alone, use Python 3.12 directly.

```sh
uv run --locked python -m score
uv run --locked python -m score -o rehearsals/take.wav
python3 -m score --trace
```

The HTML includes the score and a stereo mix. Open the printed file in a browser. Choose **Give take a new list**, then **Remove the last note**. Listen to the last offbeat of each first bar, or follow the dot above the drums with sound off. Check **Loop** to repeat the comparison. Clear it to finish the current pass. The slider moves one eighth at a time with the arrow keys. **Restart** returns to the original list. A reader can also open the transcript and find the note by time. Choose a fresh output name to keep another version. Each export stages a sibling file and replaces its destination after the write closes.

## Compare the film and the player

Every scene starts from the same tuple. The player takes its snapshot after the selected operation. In the film each eighth in 4/4 lasts 250 ms at 120 BPM. That gives six frames at 24 fps and 12,000 stereo sample frames at 48 kHz. The rehearsal uses the media clock, so the screen can catch up after a missed draw.

| Time | Film frame | Drum slot | What the player reads |
| --- | --- | --- | --- |
| 9.75 s | 234 | 7 | Reassignment leaves E♯5 at index 7. |
| 17.50 s | 420 | 6 | Both versions reach C♯5 at index 6. |
| 17.75 s | 426 | 7 | Removal brings F♯5 back at index 0. |
| 18 s | 432 | 0 | The drums start a bar while the player reaches C♯5 at index 1. |
| 31.75 s | 762 | 7 | Slice assignment restores E♯5 at index 7. |

Select **Before · 425** and **Repeat · 426** to hold either frame. The first shows C♯ at index 6. One frame later the dot lands on F♯ at index 0 and the drum triangle advances to slot 7. Open **Follow the change without sound** and choose a time to pause at the start of that note. The transcript highlights its row. Use the arrows to step by eighths.

### Why one frame matters

The player draws both stills from the score. It finds the last note that started at or before the selected film frame. The comparison uses the film’s 24 fps clock, independent of browser repaint timing. A one-frame delay at the repeat would leave C♯ sounding at frame 426. The test checks both sides of this boundary against the decoded mix.

Indices, frames and slots start at zero. In the film the underline marks the same drum slot. The quarter-note kick continues under the half-time snare. The underlying mix uses seed 307 and a peak of 0.86. The WAV export rounds that mix to signed 16-bit samples.

### How the film and player show the code

The original camera puts the source beside the note columns in landscape and above them in portrait. It uses Avenir Next and Menlo on macOS, with DejaVu Sans and DejaVu Sans Mono as alternatives. The local player uses installed fonts and stacks the sounding notes above the source on small screens.

## Bring a revision across

[lesson.py](lesson.py) is an unchanged copy. [music.py](music.py) imports the package-local lesson. Both retain the upstream [Apache 2.0 license](LICENSE). The upstream revision has no root or Audible Patterns NOTICE file. The film project maintains the camera, writer and master exports.

For an update, review the upstream diff and license at a specific revision. Copy the lesson and mix together, identify adaptations and update the link above. Run `python -m unittest discover -s tests` in the prepared environment. Compare the decoded attacks with the table, inspect the neighboring frame and repeat the original take before changing the reference.

[Return to Code to Score](../../README.md)
