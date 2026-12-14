# Crossing point

Run `uv run --locked python -m score.phase` and open the printed link. Press **Play**. The kick marks each bar and the high click marks each quarter. Every diamond starts a group. The center shows the most recent pitch.

## Hear three different rhythms

At 120 BPM in 4/4, one quarter lasts half a second. Start with a three-note group.

| Spacing | Second attack | First joint return |
| --- | --- | --- |
| Three in four beats | 32,000 samples | One bar, 2 seconds |
| Even eighths | 12,000 samples | Three bars, 6 seconds |
| Triplet eighths | 8,000 samples | One bar, 2 seconds |

The first row plays three equally spaced notes in the time of four clicks. Even eighths put two notes under each click. Try **7/8**. The second bar opens on the second note of the group. The next high click lands an eighth into the bar. A group can begin on a bar line while the click falls between them. All three line up again after six bars.

Rotate **First note** to change the pitch at each group boundary. **Clicks alone** keeps the reference rhythm. Try the quieter pad and compare **Mono** with stereo. Every setting change starts a fresh comparison on the downbeat. **Restore** returns to the first arrangement.

## Predict one attack

In a scratch copy of [phase.py](phase.py), change the first `timing("cross")` example to `timing("triplet")`. Predict how far the second attack moves and which return stays fixed. Run the check, restore the original and repeat.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_phase.py -v
```

The second attack comes 24,000 samples earlier. Both reach the next shared downbeat at frame 96,000. At 135 BPM three 4/4 bars require 85,333, 85,334 and 85,333 frames. Python uses [rational coordinates](https://docs.python.org/3.12/library/fractions.html) and rounds each absolute boundary to the nearest sample. It extends the saved timing pattern until its final boundary is an integer sample. The dial follows one bar at a time and shows up to eight return markers at once.
