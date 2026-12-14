# Find a four-note ending

Run `uv run --locked python -m score.windows` at the project root. Open `rehearsals/windows.html` and press **Play**. Turn off **Backing** to hear the guitar and pluck alone. **Loop** repeats each two-second phrase. **Play** resumes a pause. **Stop** returns the player to the first beat.

## Listen across a bar line

Start at 0. The tape plays GBED. Move the white frame to 6 with a drag, the arrows or a start button. The search reads the new selection immediately. The reels and four cards follow the audio. A live change lands on the next available pass. With Loop off, press Play again to hear it.

The first two notes stay put. D now lands at one second and E at one and a half. Python reads `tape[6:10]` from indices 6, 7, 8 and 9. A bar ends between 7 and 8. Open the page with `#start=6` to begin there.

## Compare the search results

Leave **Query** at GBDE. Stride 4 checks starts 0, 4 and 8. It skips 6. Stride 2 checks 0, 2, 4, 6 and 8. Try AAAA to hear the current slice while the search reports a phrase absent from the tape. Editing the query changes the comparison. Select a result to change the music.

With GBDE and stride 2, **Shared notes** returns GBED at 0. Both phrases share four distinct letters, so the earlier one wins the tie. **Same positions** compares the letters in order and returns GBDE at 6. Both buttons rank just the starts the stride admits.

[Python source](windows.py) · [Film tapes](tapes.md) · [Project map](../README.md)
