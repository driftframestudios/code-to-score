# Turnaround

Run `uv run --locked python -m score.arpeggio` and open `rehearsals/arpeggio.html`. Press **Play** for the tour figure. Compare **Together** and **Arpeggio**. The bass and drums keep a two-second bar. The top part moves through the same four chord tones one at a time.

## Play the tour wheel

Choose **Use tour figure** to return to the opening pattern. The wheel follows the eight chord indices from Encore, `0 1 2 1 3 2 1 2`, twice per bar. Follow the spokes clockwise from the top. In bar 1 the fourth pluck lands on A♯ at 375 ms and the fifth on E♯ at 500 ms. The same indices pick notes from D♯m7 in bar 2.

**Roll** and **Wheel** change only the view. Try **Rest · hold index** and watch for the dash. With two octaves, the second pass through the figure starts an octave higher. Choose **Encore** under **Direction** to use the pattern with your own grid.

With one octave and an eighth or sixteenth note grid, **Play the first eight steps in Free Play** carries the current bar’s first eight positions and rests to the loop mixer. The mixer repeats those positions over the two chords. The floating record carries the original performance with its full timing and sound.

## Predict the return

Set **Up then down** and keep the 250 ms grid. F♯maj7 uses indices `0 1 2 3 2 1 0 1`. D♯m7 takes over at index 2, A♯. Choose **Rest · hold index**. The silent step leaves one more pitch in the sequence, so bar two starts at index 1, F♯. **Rest · skip index** spends that pitch. **Start over** resets each bar. The two-bar loop always returns to the first index in the selected direction.

**Repeat both turns** plays both endpoints twice across a full cycle. A second octave adds four more positions. Try 350 ms notes on a 125 ms grid to hear the releases overlap. **Together** plays the original four notes for 1,800 ms. **Restore** stops, resets the controls and returns to the first chord.

## Try a single edit

In a scratch copy of [the Python player](arpeggio.py), change only `rising = phrase("up")` to `rising = phrase("down")`. Predict the first index, pitch and time before running the check.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_arpeggio.py -v
```

The first pitch changes from MIDI 66 to 77 at frame zero. The second step and next downbeat stay at frames 12,000 and 96,000. Restore the edit and repeat the check.

Python builds each two-bar phrase from a finite path and a fresh [bounded reader](https://docs.python.org/3.12/library/itertools.html#itertools.islice). The browser plays those positions with a plain sine or [Afterglow](afterglow.md). While playing, an edit takes the next available bar. A bar already inside the scheduler’s 90 ms guard keeps its original notes.

## Follow a sound from Python to the speakers

Choose **Arpeggio**, **Afterglow pluck**, **100 ms** and **Solo the chord**. The first F♯ uses `pluck-66-100`. [Python](arpeggio.py) sends its frequency, the length of 4,800 samples and the [eight harmonic weights](afterglow_voices.py). The [browser](web/arpeggio.js) builds the sound when the scheduler first asks for that key. Repeated F♯s reuse it. Choosing **350 ms** gives the same pitch a separate 16,800-sample waveform. The bass and drums still use Python recordings.

To check a change to either voice, use `score.arpeggio.bank()` as the complete Python reference. Decode the matching entry as little-endian signed 16-bit PCM, divide by 32,767 and compare the mono samples as 32-bit floats before applying stereo gains. Then play the 125 ms grid with 350 ms notes and listen across the chord change for overlapping releases.
