# Trade phrases

Play a two-bar guitar call and hear a glass pluck answer in the gap or harmonize with you. Build the offline player from the repository root, then open the printed link.

```sh
uv run --locked python -m score.duet
```

The local file at `rehearsals/duet.html` plays an eight-second loop. The bass, drums and keys stay on their own clock. **Keep answer** writes to the current tab. Reloading restores the opening score.

## Hear the first entrance

Press **Play**, then **Make an echo** and **Audition**. The guitar borrows the rhythm of Window Seat bars 9–10. Listen to its last note ring into bar 3. The answer waits one eighth, or 250 ms, before its first attack.

Choose **Mute preview** to stop the answer while the band plays on. Change a note inside the dotted outline, then audition again. **Keep answer** becomes available after the preview ends or you mute it. **Undo** reverses one edit. A new answer needs empty bars. Choose a different passage or **Clear answer** to start over.

For a harmony, select **Alongside** and **Make an echo**. In the middle register the glass plays a fifth above the guitar. Low and High move it down or up an octave. The first and third bars draw from call bar 1. The second and fourth draw from call bar 2. For a shorter reply, select **One bar**. **Delay ⅛** moves attacks one eighth later and drops any that would cross the chosen ending.

## Play your own call

Choose **Record two bars**, then play the five pads or use A, S, D, F and G. The instrument records note positions from the playback clock. It keeps the last tap within each eighth and shows how many milliseconds after the grid line it landed. **Align to eighths** moves each tap to the start of its eighth. Turn it off to recover the original timing. The answer follows the grid.

To write by hand, choose a pad and tap an empty slot. Tap a note again for a rest. **Protect call** and **Protect answer** protect each part, including its key. Changing the key or editing the source withdraws a pending suggestion.

## Ask the local model

Follow the [model setup](gateway.md), then run the optional player and open `http://127.0.0.1:8765/`.

```sh
uv run --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 --with aiohttp==3.14.5 python -m score.duet --local
```

**Ask local model** sends the musical direction, key, selected bars, reply settings and call positions to the loopback service. The model chooses one of four shapes. Repeat follows the original pads, Mirror flips the five pads around the middle, and Rise or Fall shifts each successive attack another step around those pads. The player sets the final notes and release times. **Make an echo** uses Repeat locally.

Enable **Jam once during playback** to let a timely suggestion play on a separate lane. The player reserves 90 ms before the target bar for scheduling. A late answer waits for **Audition**. **Cancel request** withdraws the turn. The timing readout compares the written onset with the first nonzero sample in the scheduled buffer. Device and speaker latency come after that measurement.

## Try one Python change

In a scratch copy of [duet.py](duet.py), change the first `route_slots` example to `delayed=False`. Predict which extra note enters before the bar closes. Run the following check and compare the reported eighth positions. Restore the original input and run it again.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_duet.py -v
```

[Write a piece](sketch.md) · [Return to Code to Score](../README.md)
