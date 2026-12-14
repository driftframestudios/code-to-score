# Who plays next?

Run `uv run --locked python -m score.relay` from the repository root. Open the printed link and press **Play**. A guitar and a bright keyboard line open together. Follow the first reply at beat 5, two seconds in. **Solo replies** isolates the changes. **Reset** returns to the original settings in the selected experiment.

The [Python score](relay.py) simulates four bars at 120 quarter notes per minute. The [browser player](web/relay.js) uses the [audio clock](../docs/transport.md) to place those sounds against the same bass and drums. The playhead shows the current beat on that clock. Worker timing comes from the score. An edit takes effect on the next available bar. Pause and change a setting to start a comparison at beat 1.

## Follow one phrase

Two producers submit A and B on guitar, then C and D on keys. A four-slot queue accepts the whole burst before the first release. On beat 4, D arrives before the consumer takes a phrase. Releases come every two beats through beat 14. Each phrase needs one more beat to start.

| Release rule | First reply | Follow B |
| --- | --- | --- |
| FIFO | A on 5 | Second in line, plays on 7 |
| Stack | D on 5 | Third from the top, plays on 9 |
| Round robin | A on 5 | Keys get a turn before B plays on 9 |
| Due-time heap | C on 5 | B has the latest target. It plays early on 11 |
| Delayed queue | C on 5 | B becomes eligible on 12 and plays on 13 |

Choose **Stalled** and **Two slots**. A and B wait, C and D arrive to a full queue, and the backing continues. The next loop repeats the same bounded experiment. [One space left](queue.md) follows a producer that can wait for capacity.

## Listen for the missing answer

Under **Join voices**, delay the keys by two beats. Fan-out gives both voices each phrase. Competing consumers divide the work. The barrier holds the guitar until the keys can join. With a three-beat deadline, the first pair enters together on 7. Shorten the deadline to one beat. The pair falls silent. Fan-out still delivers the guitar on 5.

## Retry the snare edit

S1 adds three taps after beat three in each bar. Retry while S1 is pending and both callers share one turn. Lose the receipt after S1 commits and retry. The desk returns the r2 receipt. Replay the same bar and listen for a single roll. A rim preview changes the render key. Returning to the snare reuses its cached strokes.

Start over and edit the bass first. The stale snare request leaves the bass pickup in place. Apply S2 against r2 to keep both. These decisions belong to this rehearsal. [Session commands](session.md) demonstrate recovery on a saved score.

## Change one input

In a scratch copy of the `order` docstring, change `"Round robin"` to `"FIFO"`. Predict which two phrases trade places. Run the check, restore the input and repeat.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_relay.py -v
```

[Pattern guide](../planning/patterns.md) · [Studio](../README.md)
