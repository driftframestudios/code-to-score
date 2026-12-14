# Find a four-note ending

Run `uv run --locked python -m score.windows` at the project root. Open `rehearsals/windows.html` and press **Play**. Turn off **Backing** to hear the guitar and pluck alone. **Loop** repeats each two-second phrase. **Play** resumes a pause. **Stop** returns the player to the first beat.

## Listen across a bar line

Start at 0. The tape plays GBED. Move the white frame to 6 with a drag, the arrows or a start button. The search reads the new selection immediately. The reels and four cards follow the audio. A live change lands on the next available pass. With Loop off, press Play again to hear it.

The first two notes stay put. D now lands at one second and E at one and a half. Python reads `tape[6:10]` from indices 6, 7, 8 and 9. A bar ends between 7 and 8. Open the page with `#start=6` to begin there.

## Compare the search results

Leave **Query** at GBDE. Stride 4 checks starts 0, 4 and 8. It skips 6. Stride 2 checks 0, 2, 4, 6 and 8. Try AAAA to hear the current slice while the search reports a phrase absent from the tape. Editing the query changes the comparison. Select a result to change the music.

With GBDE and stride 2, **Shared notes** returns GBED at 0. Both phrases share four distinct letters, so the earlier one wins the tie. **Same positions** compares the letters in order and returns GBDE at 6. Both buttons rank just the starts the stride admits.

## Ask for fewer windows

Keep GBDE and stride 2. Choose **Find fewer windows**. The local arranger compares the four available strides. The original search visits 0, 2, 4, 6 and 8. Stride 3 visits 0, 3 and 6. **Preview stride 3** moves the frame to the ending. The backing keeps its place. **Cancel preview** returns to the earlier search. **Keep search** accepts the change for this tab. **Undo** takes it back.

Try stride 4 first instead. It skips the ending, but it already checks only three starts. Stride 3 could recover the match with the *same* number of starts. The rule declines because you asked for fewer. You can still choose 3 yourself.

### Give a coding agent the same choice

```python
from score.windows import TAPE, fewer_windows, windows

target, step = fewer_windows(TAPE, "GBDE", start=0, stride=2)
print(target, step, windows(TAPE, step)[target])  # 6 3 GBDE
```

Change the query to GBED. Predict which occurrence moves before running it. For an arbitrary query, check for `None` before unpacking. Python prefers the current four notes when they match, then the first exact occurrence. It declines an absent phrase. It compares the lengths of four ranges after finding the target. A shorter candidate list here says nothing about ranking quality on a larger collection.

The export includes a small table keyed by target and current stride. Both the browser and the Python helper use the same rule. The tape stays fixed in this player. Every manual search edit clears the pending offer before the player takes another action. The arranger runs offline without a model or a network call.

[Python source](windows.py) · [Film tapes](tapes.md) · [Project map](../README.md)
