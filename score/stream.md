# First note in

Run `uv run --locked python -m score.stream` from the repository root. Open the printed link and press **Play**. Listen for the first bright keyboard note over the muted guitar. Switch from **Stream** to **Batch** and play again. Both use the same four notes from the [F♯ major seventh chord](arpeggio.py), the same rhythm section and the same two bars.

Select **Loop** to compare several takes over a continuous backing. Change the player or response trace while the music plays. The new choice enters at the next pass. Clear **Loop** to finish the current pass and discard any queued choice. **Stop** ends every part immediately.

## Follow the first note

[Python](stream.py) replays a small, authored recording of response chunks. The request starts at 0 ms. The first 13 bytes arrive at 80 ms. At 270 ms a newline finishes note 1. The reader checks the integer sequence number, revision and chord tone. Notes 2 and 3 arrive together at 600 ms. The last note completes the phrase at 900 ms.

The stream can play note 1 at 500 ms. The batch reserves four beats once the whole phrase is ready, starting at 1,000 ms. The [browser](web/stream.js) schedules these precomputed offsets against the audio clock. These times describe the recording and the score. Measuring model latency or speaker output would require a separate observation.

| Response trace | Stream | Batch |
| --- | --- | --- |
| Delay note 4 | The first three notes play before the last arrives at 1,850 ms | The phrase moves to 2,000–3,500 ms |
| Retry note 2 | The repeated sequence and pitch share one attack at 1,000 ms | The same note plays once at 1,500 ms |
| One slot left | Note 4 arrives at 3,400 ms, leaving exactly 100 ms for setup | Only one beat remains. The guitar continues alone with the backing |
| Miss the beat | At 3,401 ms note 4 misses the final slot by 1 ms | All four notes stay out |

The player buffers one response. A model server can batch several requests into one inference step. A listener can still receive chunks for an individual request. [Who plays next?](relay.md) explores the related choice between releasing one part at a time and waiting for every part.

## Keep one edit

Try **Cancel after two notes** on the recorded trace. The second note rings out while the remaining attacks fall silent. During playback, **Cancel preview** also stops future keyboard entries on repeats. Pick a player or trace to audition a fresh preview. The guitar and drums keep their own audio source.

Finish an uninterrupted four-note preview and choose **Keep phrase**. The editor adds the pitches and attack offsets together as revision 2. Play to hear the accepted track. **Restore r1** brings back the guitar arrangement. Both revisions live in this page. The reader rejects a stale revision, a retry with a changed pitch and gaps in the sequence. It bounds each recording to six chunks of up to 128 bytes each and each line to 48 bytes before its newline.

## Change a deadline

In a scratch copy of the `slot` docstring, change the first 400 to 401. Predict which attack moves. Run the check, restore 400 and repeat.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_stream.py -v
```

[Browser audio](../docs/transport.md) · [Studio](../README.md)
