# Where did the plucks go?

Build the two-bar comparison and open the printed link.

```sh
uv run --locked python -m score.decisions
```

Press **Play**. **Original** plays the guitar and glass arrangement from bars 9–10 of Window Seat. **A** uses a recorded choice from the [arranger](suggestion.py). It takes the rhythm of bar 65 and keeps the pitches of bars 9–10. **B** starts with the same rhythm and changes one line of [Python](window_seat.py).

## Hear the second condition

Choose **B**. On eighths 0, 3 and 6 the guitar matches first. With `elif`, Python skips the glass part on those steps. Choose **Isolate plucks** and switch between A and B. You can follow the crossed cells with the volume down. Each change starts at bar 9 during playback.

Set **Condition for B** to **Second if**. Both parts now play together. Switch **Source for B** to bar 73. This adds eighths 2 and 7 to the glass part. Switch back to **Use elif** and listen for those two attacks. The delay repeats some notes between attacks.

**Restore original** brings back the full mix and resets B. The comparison uses a copy of the opening score. Python validates both sources and prepares the combinations when it builds the player. Each selection plays locally. Your saved session stays intact.

## Predict the edit

In a scratch copy of [decisions.py](decisions.py), replace only `"elif"` in the second example with `"if"`. Predict which three attacks return, then run the example and its sampler check.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_decisions.py -v
```

Restore the input and run it again. The sampler check isolates direct attacks so a delay landing on an eighth cannot pass for another note.

[Play a duet](duet.md) · [Back to Code to Score](../README.md)
