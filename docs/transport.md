# Listen across the bar line

Play [Window Seat](../score/README.md) to edit a song in 4/4. For a shorter comparison, run **Seven** from the repository root.

```sh
uv run --locked python -m score.seven
```

Open **rehearsals/seven.html** and press **Play**. The guitar marks groups of three, two and two eighths. Choose **One eighth earlier**. The last glass attack moves from slot 6 to 5, on top of the guitar. **Original** restores the written pickup. Try cancelling the edit during a bar. Compare with **rehearsals/seven.wav**, a stereo render of the written two-bar loop. Both files are replaced on the next render.

## Catch the next available bar

In [Free Play](../score/freeplay.md#play-a-drop-or-flourish), the browser keeps the original bar scheduled while it prepares a drop. If fewer than 90 ms remain when the new buffer is ready, the existing downbeat plays and the browser tries the next one. It reads the chord and the following chord from the same take, including the return from bar eight to bar one. A mute can cancel a queued phrase until that bar is committed. Only a scheduled bar advances the phrase. Replacing a future bar reuses its position in the phrase.

The player keeps the sounding answer and its release together. It substitutes that release for the written answer’s echoes on the next bar. Pause cancels the live turn. Resume restores the written part over the release that actually led into the interrupted bar. Muting the answer fades that release over 10 ms. When another bar has already locked, the second restored bar follows the first restored part.

The final pickup uses the same arrival window as Arrangement. The optional rest takes beat three of the last bar. A normal drop keeps the band moving.

## Why two bars have different lengths

The [Python clock](../score/clock.py) uses a rational number of samples per eighth. At 113 quarter notes per minute, each eighth lasts 30/113 seconds. It rounds each absolute sample boundary once, then subtracts the start of the bar. At 48 kHz the first bar spans 89,204 samples and the second spans 89,203. The loop repeats that fixed 178,407-frame recording. The extra glass echo near the end returns over the first chord.

[The offline render](../score/arrangement.py) and the [browser mixer](../score/web/transport.js) use the same onsets and sample bank. Both mix backing, drums and written voices in order. The browser carries the preceding bar’s release tails into each new bar. These arrangements limit each tail to the next bar. The sample bank travels inside the page and the player decodes each voice on first use.

## Check an interruption

- During playback, resize the window. The display follows the audio clock. The current bar and the next downbeat already have audio buffers. A revision replaces the next buffer if at least 90 ms remain after preparation. Inside that guard the existing downbeat stands and the edit waits for a later bar.
- Queue **One eighth earlier** during the first bar, then leave the tab and return. **Resume** continues the original bar with its echoes. The queued pickup arrives on the next downbeat. An edit inside the 90 ms guard still waits for the following bar. A long delay that exhausts prepared audio also pauses playback. Seeking retires the old sources. A new play request owns its own callbacks. When replacing a player, call `dispose()` to remove its listeners and release the audio context.
- Compare the scheduled downbeat and the first changed attack with the WAV. Browser buffer times describe scheduled sound. Measure speaker or headphone delay separately on the listening device.

[Developer notes](development.md) · [Seven score](../score/seven.py)
