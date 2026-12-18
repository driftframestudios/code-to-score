# Hear a queue change a chord

Run `uv run --locked python -m score.modulation` from the repository root. Open `rehearsals/modulation.html` and press **Play**.

Choose **Solo pad**. Select 0 and 4 above the filter controls. The same chord plays both times. Listen for the high harmonics that come through as the filter opens. Try **Reverse** to make the full queue sound darker. **Reset mapping** restores two items, 800 Hz and 25 ms of filter smoothing. **Restore score** also resets the band, envelopes and mixer.

## Follow one value

**Add** appends an item. **Take** removes the oldest one. A numbered button starts a fresh queue at that depth. Choose **View queue as a tuple** to see the same items as a tuple. The length stays the same and playback continues on the same audio buffer.

Each step raises the cutoff by half an octave. The [Python score](modulation.py) computes the five values and both directions. The player shows the current expression, the mapped value and the curve. **Amount** blends between the middle value and the selected point. **Bypass** holds the middle value while the queue changes.

| Pad control | Full range | What changes |
| --- | --- | --- |
| Filter cutoff | 400–1,600 Hz | The filter envelope moves each of two low-pass stages from 24% of this frequency toward the full value. Smoothing sets the response time in milliseconds. |
| Pitch shift | −12 to 0 semitones | The pad moves up an octave from the lowest setting. |
| Pulse width | 14–50% | The high portion of the pulse widens until the even harmonics cancel. |
| Onset delay | 0–100 ms | The pad enters later while the lead keeps its place. |
| Gain | −16 to 0 dB | The pad grows louder against the same backing. |
| Echo send | 0–60% | One copy of the pad enters on the opposite side 375 ms later. |

The two pad envelopes set attack, decay, sustain and release independently. Compare **Sustain** with **Short**. A short gate releases after 125 ms, even during a longer attack. Release starts from the level reached at that moment. **Across the loop** keeps the gate open to the next bar. Listen for D♯m9 fading under the opening F♯maj7. The [player](web/modulation.js) folds ringing samples and late echoes into the opening before looping at 48 kHz.

## Compare the same melody

Choose **Restore score** and **Solo lead**. Halo uses the soft guitar, Velvet uses electric piano and [Afterglow](afterglow.md) uses the Super Reel pluck. Glass, Dub, Acid and Plain use the same written pitches. The builder matches the first third of a second of each note by root mean square level, with a peak ceiling. Compare by ear at a comfortable volume. **Mono** averages left and right.

| Rhythm | First C♯5 | A♯4 | Next downbeat |
| --- | --- | --- | --- |
| 4/4 straight, quarter = 120 BPM | 250 ms | 500 ms | 2,000 ms |
| 4/4 swing, quarter = 120 BPM | 325 ms | 500 ms | 2,000 ms |
| 7/8 grouped 2 + 2 + 3, eighth = 250 ms | 250 ms | 500 ms | 1,750 ms |

Change **Drums** while the lead is soloed. The attacks stay put. Bring the band back to hear the stop, delayed rim, snare roll or half-time feel. **Hat seed** repeats a particular set of hat levels. The final two rim echoes land 125 ms and 312.5 ms into the next loop. Changing meter starts a fresh pass. Other edits crossfade at the current loop position.

## Check the decision in Python

In a scratch copy, change the first input in the `cutoff` docstring from 2 to 0. Predict both frequencies and run `uv run --locked python -B -m unittest discover -s tests -p test_modulation.py -v`. The first frequency changes from 800 to 400 Hz. The other stays at 1,600 Hz. Restore the input and rerun. The same checks follow the offbeat and the next downbeat through both rhythms.

[Studio overview](../README.md) · [Signal and arrangement notes](../planning/soundscapes.md)
