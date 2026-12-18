# Fill the answer track with Python

Run the studio at the repository root. Open the printed file in your browser. Pick a guitar motif and press **Play**. The answer starts empty. Choose a pattern to hear what fills it.

```sh
uv run --locked python -m score.patterns
```

A pass lasts four seconds. The bass, drums and pads move from F♯maj9 to D♯m9. **Solo pair** lets you hear the guitar and answer together. Each row holds eight steps per bar. Step 0 starts on the downbeat. The Python panel counts from the start of the loop, so step 11 means bar 2, eighth 3. Each step lasts a quarter second.

## Hear the order of two operations

Choose **heapq**. A switch turns on the snare echo at the same instant as a hit. Both events have the same time in the queue. The second field, the insertion number, determines which one runs first. Play the two settings in turn.

| Setting | First hit at 2.75 s | Second hit at 3.75 s |
| --- | --- | --- |
| Switch first | E · echo starts at 3 s | E · echo crosses into the next loop |
| Hit first | D · dry snare | E · same echo over the downbeat |

Open **See the Python that builds the answer** to inspect the queue. The first dry attack sounds the same as the start of the wet one. Listen one step later for the difference. Choose **Undo** to reverse the most recent edit.

## Try the same phrase three ways

- **Composite** combines passages. Sequence puts the answer in the second bar. Parallel starts both in the first bar. The combined passage takes eight steps and the backing carries on through the second bar.
- **Visitor** walks a group and applies a function to each note. Select Reply. An octave down takes the first glass pitch from MIDI 73 to 61. Check that the guitar still plays 73 on eighth 1. Unison restores the original pitches.
- **Factory** constructs each sound with its own envelope and stereo sends. Compare the quick glass attack with the slower keys. The note numbers and steps stay fixed.

Run the same edit from Python with `uv run --locked python`. The reply begins at step 9, one eighth into the second bar.

```python
from score.patterns import build

take = build("reply", "Visitor", "Octave down")
print([(n.step, n.pitch) for n in take.notes if n.lane == "answer"])
```

[Trace a note to Python](note.md) to transpose one occurrence or both linked notes while the loop plays. [Reshape a whole answer](exchange.md) in your own Python session and bring the proposed pitches back for a preview.

## Keep a particular note

Choose **Detach answer**. The sound stays the same. The guitar now follows the motif selector while the answer keeps a copy of the earlier choice. Change the motif to hear the difference. **Link answer** reconnects the two parts.

Select a note or rest under **Write a note** and tap a pad in the answer row. A star marks your edit. Its position belongs to the bar and step you chose. A new pattern can put another note in that position. Compare **My edits** and **New notes**, then press **Keep**. The choice affects the overlapping positions. Your other edits survive either way. **Compare generated notes and edits** shows the generated and edited sounds side by side.

**Discard** restores the kept version. **Undo** steps through pending edits first and kept versions after that. The studio holds up to 64 of each in this tab.

## Reopen a kept take tomorrow

Choose **Keep**, then **Save for 24 hours**. The browser shows the local expiry time. One saved pattern fits in this slot. To replace it, confirm the new save or choose **Cancel** to keep the previous copy and its expiry.

Reloading starts from the written score. Finish or discard a pending edit first. **Open** puts the saved version in preview. **Discard** returns to the kept arrangement. **Keep** accepts the preview. **Forget** removes the saved copy while the current take keeps playing. Opening and keeping leave the original expiry in place.

Try **Reply** with **Visitor** and **Octave down**. In [Trace notes](note.md), preview a fifth up on the first glass note alone. Keep and save. Reload, open the saved copy and listen at 2.25 seconds. The first glass note is MIDI 68. Its neighbor at 3 seconds stays at 66. The guitar stays at 73.

The browser stores the motif, pattern, setting, detached answer, pins and changes to individual notes. Typed calls, prompts and audio stay out of the saved copy. The player rebuilds each pin’s original note from the kept arrangement before checking future overlaps.

Storage belongs to one browser profile and origin (protocol, host and port). Opening an HTML file directly with `file:` can give that file separate storage or block saving. Private browsing and clearing site data can remove a copy early. The studio checks the browser clock when it opens or you use a storage control. It clears expired data on the next check, so the bytes can remain longer than 24 hours. Use **Forget** for immediate removal.

## Extend the instrument

[The Python builder](patterns.py) exports approved combinations of motif, operation and setting. Each produces two fixed rows and a span. One group combines two single-bar phrases. Each lane admits one attack per step. The editor takes one pass over the two rows, expands at most three sends per note and keeps the previous bar’s release tails. The [transport](web/transport.js) schedules changes at the next available bar with a 90 ms guard. The highlighted pads follow the playback clock. The grid shows the pending notes while an earlier bar finishes.

When adding a setting, give it a playable example in `OPERATIONS`, compile it in `build`, export its function in `sources` and describe the audible change beside the control. Run `uv run --locked python -m unittest discover -s tests -p 'test_patterns.py'` to replay the Python examples. The [score compiler](compose.py) accepts longer arrangements with nested groups and repeat limits.

[Project map](../README.md) · [Motifs](motifs.md) · [Studio transport](../docs/transport.md)
