# Who gets the fill?

Run `uv run --locked python -m score.routing` and open the printed file. Press **Play** and try the three routing buttons. **Solo fill** lets you compare the bass and pad without the drums and backing chords.

## Follow one attack

Select the first column. The top cell shows a chord degree. The bass and pad rows show MIDI pitches. The outlined column stays selected while the playhead moves. Each pass lasts four seconds. Edits enter the [next available bar](../docs/transport.md).

| Routing rule | Step 0 in the verse with both parts available | Python choice |
| --- | --- | --- |
| Chain of Responsibility | Bass takes MIDI 42. The pad waits. | Ask a generator for its first eligible part. |
| Observer | Bass and pad both play 42. | Send the trigger to every current subscriber. |
| Mediator | Bass plays 42. The pad moves up to 54. | Let one function resolve a shared register. |

Choose **Observer** and set **Pad listens** to **Bar 2 only**. Select the first step of the second bar. The pad joins the bass on 39. Switch **Section** to **Break**. The same trigger now reaches the pad alone. The first bar has no new attacks from the fill. You may hear the previous pad trail over the downbeat.

The **Python** menu pairs each pattern with a function and an example. To try a different subscription in a Python session, run `uv run --locked python` from the project root.

```python
from score.routing import destinations

destinations("Observer", "Verse", "Bar 2 only")
# [('bass',), ('bass', 'pad')]
```

## Find the missing repeat

Choose **Original**, then **Save snapshot**. Select **Reuse spent reader**. The first pass consumed the iterator, so playback gets no notes from it in bar 2. **Preview takes one** models a preview reading step 0 before playback. A fresh iterator brings the full line back at step 8. Crosses show skipped steps. Dots in the score are written rests.

**Fresh each bar** restores both passes. Change **Pitch** to **Lift bar 2**. The iterator supplies occurrences in order. A visitor changes the pitch of the second occurrence of the phrase. Step 8 moves from 39 to 51. Step 0 stays at 42.

- **Interpreter** expands the parenthesized group twice. `(1.35)2` becomes `1.351.35`. Moving the parentheses in `1.(35)2.1` repeats only the third and fifth.
- **Template Method** keeps the first six steps and passes the ending to a replaceable function. **Fifth to root** puts 5 and 1 in the last two slots.
- **Strategy** swaps the timing function. Select **Delay offbeats** and inspect step 15. It starts at 3,875 ms, an eighth of a second later than the straight version.

## Return to an earlier sound

A **Command** records an edit with its before and after settings. **Undo** and **Redo** walk through up to 32 edits. A new edit after Undo replaces the unused redo history. A **Memento** captures one set of settings independently. Choose **Recall** to hear the saved version. Undo brings back the take you just left. The snapshot stays in the open page. Solo controls monitoring separately.

[Python](routing.py) prepares the phrase and routing tables separately so each rhythm can use every route. The [browser](web/routing.js) pairs the selected tables, draws the score and schedules the same events. The command and snapshot functions show Python equivalents of the browser history operations. The flat settings contain strings, so a shallow copy preserves the saved values.

[Pattern studio](patterns.md) · [Project map](../README.md)
