# Rehearse One note early

The player uses [the original Python lesson and stereo mix](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/84e2493842a883d54a33909728300f8b938a4bbc/audible-patterns) from Audible Patterns by Driftframe Studios. Choose **Give take a new list**, then **Remove the last note**. Listen to the last offbeat of each first bar. With sound off, follow the dot above the drums.

## Repeat the comparison

From the repository root, use [uv](https://docs.astral.sh/uv/) with CPython 3.12. The first run prepares NumPy 2.5.5. Later runs can use the prepared environment offline. For the score alone, use Python 3.12 directly.

```sh
uv run --locked python -m score
uv run --locked python -m score -o rehearsals/take.wav
python3 -m score --trace
```

The HTML file includes the entire score and a stereo PCM mix. Open the printed address in a browser. The slider moves one eighth at a time with the arrow keys. **Restart** returns to the original list. A reader can also open the transcript and find the note by time. Choose a fresh output name to keep another version. Each export stages a sibling file and replaces its destination after the write closes.

## Compare the film and the player

Every scene starts from the same tuple. The player takes its snapshot after the selected operation. In the film each eighth in 4/4 lasts 250 ms at 120 BPM. That gives six frames at 24 fps and 12,000 stereo sample frames at 48 kHz. The rehearsal uses the media clock, so the screen can catch up after a missed draw.

| Time | Film frame | Drum slot | What the player reads |
| --- | --- | --- | --- |
| 9.75 s | 234 | 7 | Reassignment leaves E♯5 at index 7. |
| 17.50 s | 420 | 6 | Both versions reach C♯5 at index 6. |
| 17.75 s | 426 | 7 | Removal brings F♯5 back at index 0. |
| 18 s | 432 | 0 | The drums start a bar while the player reaches C♯5 at index 1. |
| 31.75 s | 762 | 7 | Slice assignment restores E♯5 at index 7. |

Indices, frames and slots start at zero. In both film layouts, compare frames 425 and 426. The filled dot jumps to the first column while the underline advances to the final drum slot. The quarter-note kick continues under the half-time snare. The underlying mix uses seed 307 and a peak of 0.86. The WAV export rounds that mix to signed 16-bit samples.

The original camera puts the source beside the note columns in landscape and above them in portrait. It uses Avenir Next and Menlo on macOS, with DejaVu Sans and DejaVu Sans Mono as alternatives. The local player uses installed fonts and stacks the sounding notes above the source on small screens.

## Bring a revision across

[lesson.py](lesson.py) is an unchanged copy. [music.py](music.py) imports the package-local lesson. Both retain the upstream [Apache 2.0 license](LICENSE). The upstream revision has no root or Audible Patterns NOTICE file. The film project maintains the camera, writer and master exports.

For an update, review the upstream diff and license at a specific revision. Copy the lesson and mix together, identify adaptations and update the link above. Run `python -m unittest discover -s tests` in the prepared environment. Compare the decoded attacks with the table, inspect the neighboring frame and repeat the original take before changing the reference.

[Return to Code to Score](../../README.md)
