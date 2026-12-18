# Note Atlas

Turn a Python collection into a two-bar arrangement. Trace each note from the original list position to the step where it plays.

```sh
uv run --locked python -m score.atlas
```

Open the printed file. Press **Play**. The lead plays over D minor and G, with a bass line and a two-step beat. Choose **Lead only** to hear the attack times. **Plain** keeps the same score and replaces the Afterglow pluck with a simpler tone.

## Hear a tie

Select F4 **#1** in the result. At 120 quarter notes per minute, each eighth lasts 250 ms. F4 and A4 both start on step 2, half a second in.

1. Choose **Reverse tie**. A4 comes first in the list. Both notes still start together.
2. Compare **First wins** and **Last wins**. When one entry can occupy each step, the first rule keeps F4 and the second keeps A4. D4 stays at step 3.
3. Choose **Traced note**. With the last rule, F4 **#1** falls silent. Select A4 **#2** to hear its replacement. **Restore** returns to the written phrase, full mix and original sound.

The strip above the map shows the sixteen steps. The map shows **events**, with a separate number for each source entry. The dash at source **#5** marks a rest. Empty steps have no entry. Both leave space for earlier notes to fade. A tap on either end of a line selects the same source across comparisons, including every return visit on a walk. A check mark and dashed line identify your selection.

## Change the arrangement

| Collection | What to try |
| --- | --- |
| Sequence | **Copy** raises the first D in a shared list. The copied list keeps D4. **Move** keeps start times for the slice and fits a rotation or reversal to the original slots. **Reader** consumes the first three events before playback. **Pair** compares five accents with a default for the remaining events. |
| Mapping | **Lookup** isolates one octave. **Group** gathers pitches onto consecutive steps or keeps the chord together at its onset. **Count** filters by frequency. **Membership** selects a chord. **First only** keeps D5 at step 8 until the key changes from pitch to pitch class. |
| Search | Find D4 A4 F4 at source index 10. A hop of three examines offsets 0, 3, 6 and 9. A hop of one reaches 10, so the lead enters at step 12, three seconds into the loop. **Prefix index** spends eleven windows building a tree, then follows three pitch keys. |
| Structure | **Section tree** plays one event per node. Breadth first puts the right child **#7** third. **Walk** starts at **#0** with seed 19. Compare six and twelve visits, then favor the first exit four to one. **Dependencies** plays a cue per job in render order. Making the call depend on its own mix closes a cycle and stops playback. Choose **Acyclic** and press **Play** to recover. |

In **Search → Rank**, windows starting at 0, 1, 9 and 10 share all three pitches. Python’s stable sort keeps them in scan order. **Top 3** compares nine positions and leaves out the exact match. **Top 4** compares twelve positions and finds it. **Reverse ties** scans backward, bringing the ending to the front. The position count covers the second comparison. All four choices first rank the same eleven windows.

## Inspect the Python

Open **See the pitches and steps Python receives** for the pitches, step numbers and any extra inputs. The compact expressions on the panel show the operation to look for in [atlas.py](atlas.py). Python prepares the choices when you build the file. The browser reads those event records and schedules them on its audio clock. Choosing another operation or sound starts from step zero. Pause and Play resume the current take.

To try a different gesture, change the first accent in `readers()`, rebuild and compare **Pair** with the written lead. Keep the source numbers fixed for the comparison. A source index identifies one occurrence even if two pitches match or one event plays several times. The [player](web/atlas.js) uses that identity for the highlighted paths and the isolated sound.

[Studio overview](../README.md) · [Film tapes](tapes.md)
