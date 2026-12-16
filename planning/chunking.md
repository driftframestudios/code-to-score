# Which cut keeps the ending?

Play the same four-note contour in two keys. Both excerpts start the louder phrase 2.5 seconds in. In `ending-5-9.wav`, A G B D crosses a bar line. In `one-note-early-3-7.wav` each note is a semitone lower and the attacks come twice as fast.

```sh
uv run --locked python -m score.search "69 67 71 74" --mode motif --play 1
uv run --locked python -m score.search "69 67 71 74" --mode motif --play 2
uv run --locked python -m score.chunk_trial
```

## What the cut changed

Count notes from zero. At width eight and overlap two, the first chunk ends at note 7. The next starts at 6. The ending needs notes 5 through 8. The search still finds the related phrase in *One note early*, so a check for any answer passes. Sharing one more note moves the second cut to 5 and recovers both occurrences.

| Notes per chunk | Overlap | Chunks | Note references | Queries with a hit | Occurrences found | Mean recall at 3 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 0 | 4 | 16 | 4/10 | 4/13 | 35% |
| 4 | 3 | 13 | 52 | 10/10 | 13/13 | 100% |
| 6 | 3 | 5 | 28 | 10/10 | 13/13 | 100% |
| 8 | 0 | 3 | 19 | 8/10 | 10/13 | 75% |
| 8 | 2 | 3 | 21 | 10/10 | 12/13 | 95% |
| 8 | 3 | 3 | 22 | 10/10 | 13/13 | 100% |

The [offline study](../score/chunk_trial.py) tries widths 4, 6 and 8 with overlaps 0, 2 and 3. It selects on the 20 glass notes from *Window Seat* bars 73–76. Among settings that recover all 17 four-note patterns, it minimizes note references, then chunk count. The selected 8/3 cut needs 29 references in four chunks. The table shows selected comparisons on two other scores held out of that decision. The command reports every setting.

The study reads adjacent intervals from the uncut scores, groups identical patterns and starts each query on middle C. Tuning and evaluation share zero interval patterns. Each query contributes its fraction of relevant source spans found among the first three. Three patterns appear twice. Both absent patterns returned empty results. This measures retrieval on short monophonic scores. Assess rhythm, chord fit and listener preference separately.

## What the player uses

[Motif search](../score/search.py) applies the project scope first. The [chunk iterator](../score/chunks.py) counts attacks within one source and expands each chunk to four-note spans. Each offset has one owner, even when chunks overlap. Ranking favors the smallest pitch shift and retains at most three matches. Playback reopens the source by ID and digest under the current grant. The clip uses the original slots, including pickups.

The [ranking comparison](../score/ranking.py) keeps short phrases whole and handles longer sources by length. The saved arranger requests whole bars. The existing literal note scan and the four-note sliding baseline already covered every offset. The new route adds transposed matches and preserves the existing public retrieval documents. Note references count positions inside chunks, including shared notes. They measure neither model tokens nor elapsed time.

[Search a phrase](../score/search.md) · [Retrieval design](retrieval.md) · [Evaluation guide](../EVALS.md)
