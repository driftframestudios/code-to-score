# Hold the common tones

Hear how a chord can change while three notes stay on the same keys. Run the player from the checkout root and open the printed address.

```sh
uv run --locked python -m score.voicing
```

**Play** starts a pair of bars at 120 beats per minute. The first bar borrows eight plucks from [Afterglow](afterglow.md#hear-a-chord-one-note-at-a-time) and spreads them over eighth notes. The dashed line follows those plucks. The solid line follows the answer. Each comparison starts the pair over. The original stays available in this tab.

## Listen to the fifth note

- **Local rule** keeps F♯4, A♯4 and C♯5 in place as F♯maj7 becomes D♯m7. E♯5 drops two semitones to D♯5. You hear that change one second into bar 2. The bass already moved to D♯ on the downbeat.
- **Raise an octave** puts that D♯ on D♯6. Tap the fifth pad or press **5** to hear it alone. The trace shows the source, Python index, chord degree and MIDI note. The first four plucks keep their pitches.
- **Nearest motif** plays the closest pattern using the second chord in root position. All four voices move. Select **Close voicing** and **Local rule** to recover the opening comparison.

Change the second chord to Bmaj7. F♯ and A♯ still hold. Look for the diamonds where C♯ and E♯ move to B and D♯.

## Ask for a different shape

**Recorded example** replays a fixed choice of Turn after a simulated wait. Its fourth pluck reaches D♯5 one eighth earlier than Dance in the opening setup. Change the chord or withdraw Turn during the wait. The player cancels that request and returns to the local rule. With every source off, the second bar keeps its bass and drums. Enable Dance to recover the original shape.

[The Python search](voicing.py) scores each allowed source by matching positions in the opening sequence, including repeated notes. Rise and Turn tie on three positions. Source ID breaks the tie. **Trace the Python choices** shows the selected pattern, voicing and version. The rule tries two octaves for each chord tone, sorts the resulting pitches and favors the most stationary voices. Among ties it minimizes total travel in semitones, then picks the lower pitch tuple.

## Ask the local model

The ordinary file works offline. To try an installed model, follow the [local setup](gateway.md#check-your-machine), run the optional player and open `http://127.0.0.1:8765/`.

```sh
uv run --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 --with aiohttp==3.14.5 python -m score.voicing --local
```

**Ask local model** sends the chord choice, register, approved source IDs and versions, model pin and score context to the loopback server. The model receives the chord pitches, opening pattern and eligible choices. It selects one source for bar 2. Python sets the available pitches. The player fixes the pulse, bass and drums.

**Replay local take** reuses one answer in this tab. The player checks the score revision, two-bar arrangement, target chord, register, source versions, model and editing scope again before playing it. A change retires the previous answer. A timeout restores the local rule. Stop the optional server with Ctrl+C.

## Try the search in Python

In a scratch copy of [voicing.py](voicing.py), change the second example in `lead` from `leap=True` to `leap=False`. Predict the last MIDI pitch, run the check, then restore the input and run it again.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_voicing.py -v
```

[Afterglow instrument credits](afterglow.md#source-and-comparison) · [Project map](../README.md)
