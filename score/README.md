# Window Seat

Compare two independent Python conditions with an `if` and `elif`. Window Seat plays the same guitar and glass notes under each rule so you can tell which branch contributes a part. [Start the full studio](../README.md#run-the-studio-locally) or build this player on its own.

## Run the player or render the written score

Run from the repository root with [Git and uv set up](../docs/setup.md).

```sh
uv run --locked python -m score window-seat
uv run --locked python -m score window-seat -o rehearsals/window-seat.wav
```

Open the printed HTML file in a browser. Choose **Play from start** for the full arrangement. To audition bars 9–10, switch **Song** to **Loop**, select either bar in the pair and choose **Play**. The WAV command renders the written arrangement. Browser edits stay in the open page.

### Reuse a part in another arrangement

In the full studio, open the floating record to [bring the selected part into Free Play](freeplay.md#bring-a-part-from-an-instrument). **Original, then reply** keeps the guitar and plucks at their original timing. **Add a transition** uses the eight-step guide to [build a new arrangement](freeplay.md#arrangement).

In Free Play, [add a fill, drop or breakdown](freeplay.md#play-a-drop-or-flourish). Your original plays first. The studio queues drops on the loop that follows.

## Put both parts on the downbeat

The record starts at slot 0 and moves clockwise. Each step lasts an eighth. Drag from a numbered pad, press a direction arrow or type a tuple in **Python**. The controls affect the selected pair only. At bars 9–10, try these changes.

![Window Seat showing the guitar and pluck rings beside the Python condition and audition controls](../docs/window-seat.png)

| Plucks | Second test | Listen for |
| --- | --- | --- |
| `(1, 4, 7)` | `if` | The glass answers the guitar. |
| `(0, 3, 6)` | `if` | Both conditions yield a voice on every shared step. |
| `(0, 3, 6)` | `elif` | The guitar wins every shared step. Only its attacks remain in **Dry pair**. |
| `(0, 3, 7)` | `elif` | The last pluck comes through on its own. |

Turn up **Attack ramp** to soften the start of the plucks. The dial adds a linear ramp to the instrument's own envelope. The range inputs also accept arrow keys. On phones use **Rings**, **Python** and **Audition** to switch panels.

**Keep** accepts a preview for this session. **Undo** discards the draft first, then steps through earlier takes for that pair. **Restore original** previews the written rhythm and sound. Incorrect or unfinished tuples stay in the editor while the last valid rhythm plays. Escape restores that rhythm.

## Follow the timing

[The score](window_seat.py) maps a pair to the written slots. It runs the original independent conditions and the exclusive alternative over all combinations of membership. The browser looks up the resulting voices and shows the generator body. It accepts ascending tuples of distinct slots. A skipped note retains its place in the pitch sequence. The browser treats the fields as data.

[The band](band.py) supplies the backing, chord changes and a bank of synthesized samples. The first pluck takes the guitar's top C♯. The bass changes from a rounded tone to a short saw before a keys break. The two-step kit enters at bar 49. In the last bar the rim carries into the first guitar chord. The offline file represents a steady loop, so the tail is audible on the first pass too.

[The transport](web/transport.js) prepares audio by bar at 48 kHz. A standalone player carries its sample bank inside the page. The [portable studio](../docs/delivery.md) shares sounds between players in the same folder. Each bar includes the previous take's release tails. The player schedules the current bar and the next bar together. An edit can replace the next buffer while at least 90 ms remain. Edits inside the last 90 ms can land a bar later. **Queued** identifies a change still waiting to play. Moving to another tab pauses the transport. Use **Resume** to continue.

## Review a change

For a Window Seat suggestion, [follow the source bar through the tool trace](../runbooks/trajectory.md) and [compare the judge with the access rules](../runbooks/judge.md). The rehearsal uses a separate copy of the written score.

Run `uv run --locked python -m unittest discover -s tests`. For the instrument, run `npx --package typescript@5.9.3 tsc -p score/web` and try the table in Chromium and WebKit. Keep a change, undo it and resize with an unfinished tuple. Inspect the selected pair, the sounding voices and the neighboring drums. Browser audio timing and speaker latency need separate listening checks.

The [independent conditions](reference/duet.py) and [instrument excerpts](reference/instruments.py) come from Driftframe Studios' [Two parts, one downbeat](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/duet.py), [guitar, glass and bass](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/duet_music.py) and [saw voice](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/verse_music.py). They retain the [Apache 2.0 license](reference/LICENSE). The excerpts use local imports and a seconds-based saw gate. Window Seat supplies its own arrangement and controls.

[One note early](reference/README.md) · [Return to Code to Score](../README.md)
