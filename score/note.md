# Move between a note and Python

Run Pattern studio at the repository root. Open the printed file and choose **Reply** under Guitar motif. Select **Visitor**, leave **Octave down** active and press **Play**.

```sh
uv run --locked python -m score.patterns
```

## Change one note, then both

Choose **Trace notes**. Select **61** in the second bar. Its first glass attack lands at 2.25 seconds. The guitar plays the same motif an octave higher in bar 1.

Move **Semitones** to 7. Python shows `transpose(61, semitones=7)`. **Preview** puts the higher note in the loop at the next available bar. Then change the 7 to 5 in the text, select **Change both linked notes** and preview again.

| What plays | Guitar at 0.25 s | Glass at 2.25 s | Glass at 3 s |
| --- | ---: | ---: | ---: |
| Original MIDI pitches | 73 | 61 | 66 |
| Add 7 to the answer alone | 73 | 68 | 66 |
| Add 5 to both original pitches | 78 | 66 | 66 |

**Back to note** returns focus to the selected pad. **Undo** reverses the last preview. **Keep** accepts the arrangement in this tab. The running bar finishes on its previous revision. A downbeat inside the [scheduling guard](../docs/transport.md) also keeps its prepared audio.

Try **Composite** and switch between Sequence and Parallel. The answer moves between bars. Its edit follows the occurrence `answer/reply.1`. The guitar has its own occurrence, `guitar/reply.1`. **Detach answer** gives the answer an independent copy. Turn off **Trace notes** to [pin a sound](patterns.md#keep-a-particular-note) to a fixed step. **Clear edits** clears pins and note changes.

## Keep a draft while the score plays

Leave a call unfinished and switch to another note. Return to the original pad to resume typing at the saved cursor. The loop keeps the last playable version. A change to the score, including Keep or Undo, advances the revision. A draft from an earlier revision stays readable. **Reset call** replaces that draft with the current call so you can review a fresh edit. Reloading starts a new arrangement.

## Follow the source

The note panel shows the pattern, lane, source slot, revision and onset. Open the file and line range to inspect the actual [Python operation](note.py) embedded in the export. A pitched note takes a whole number of semitones from −12 to 12. The source pitch comes from the selected event. With **heapq**, choose a snare and change `snare(echo=True)` to `snare(echo=False)` to hear just the attack.

[The exporter](patterns.py) calls the handlers once for each supported choice and includes the corresponding sample keys. [The editor](web/note.js) matches a single line of up to 96 characters against those calls. Text stays data. The slider and text field select from the same results. The editor checks the draft revision before passing the edit to the [two-bar player](web/patterns.js). The page includes every sound for offline use. The player decodes each sample on first use.

[Pattern studio](patterns.md) · [Project map](../README.md)
