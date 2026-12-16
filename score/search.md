# Find an answer and hear its source

Search the reviewed examples from the repository root. Each result gives its rank, source bars, match reason and a link to the Python operation. Eighths start at zero. Use `--play 1` to write a stereo WAV for the first result. Open the printed path. Repeating the same export replaces that excerpt.

```sh
uv run --locked python -m score.search "offbeat answer" --play 1
uv run --locked python -m score.search "take.pop()"
uv run --locked python -m score.search one-note-early --mode id --play 1
uv run --locked python -m score.search GBDE --mode notes --play 1
uv run --locked python -m score.search GBED --mode notes --play 1
uv run --locked python -m score.search "69 67 71 74" --mode motif --play 2
```

## Compare the two endings

Open `rehearsals/ending-6-10.wav`. Listen at 3 seconds for G, B, D, E. The louder notes cross from bar 2 into bar 3. Compare the opening of `rehearsals/ending-0-4.wav`. E comes before D. Both phrases use the same four pitch classes. The solo keeps the surrounding notes quieter and uses one tone throughout.

The [original tape](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/ending.py#L5-L29) reads `GBEDBAGBDEGA`. Count from zero.

| Window starts | Four-note candidates | Where is GBDE? |
| --- | --- | --- |
| 0, 4, 8 | GBED · BAGB · DEGA | Across the last cut |
| 0, 2, 4, 6, 8 | GBED · EDBA · BAGB · GBDE · DEGA | Offset 6 |

The local search tries every start once. That also catches a phrase at an odd offset. Each distinct occurrence keeps its own position even when two matches overlap.

## Choose a search

- **Words.** Search the description, operation and sound settings. Use up to eight words in 120 characters. Quotes, underscores and punctuation separate words. Operators such as OR count as words. All terms must match. SQLite FTS5 ranks the eligible phrases by ascending BM25 score, then by ID. If FTS5 is unavailable, use one of the other routes.
- **Notes.** Supply up to 32 natural letters A through G in order. This compares pitch classes across octaves. Listen for timing, rests and duration in the source. Results follow source ID and then note offset.
- **Motif.** Enter four MIDI pitches from 24 to 108 separated by spaces. This finds the same intervals in other keys. The closest pitch comes first. Ties follow source ID and then note offset. Playback uses the original pitches and rhythm. [Compare the chunk boundaries](../planning/chunking.md) that keep a phrase together.
- **ID.** Supply the exact source name, such as `window-89`. The source must still be available to the active project.

## Use a hit in a reply

Call `search(lib, project, query, mode="text", limit=3)` with a [reviewed library](library.md). The local pilot builds a temporary text index from that project's eligible phrases for each word search. This keeps private words out of other projects' ranking statistics. The index closes before the search returns. A query with zero matches returns an empty tuple.

Before opening a result or using it in a reply, call `lib.read(project, hit.id, hit.digest)`. Drop a missing reference. For a current phrase, use `phrase.notes[hit.start:hit.stop]` and the matching slots. `audition(phrase, hit.start, hit.stop)` returns the first source eighth and the stereo excerpt. The score and the musician's permissions govern edits. Treat retrieved text as reference material.

[Source timing and rights](library.md) · [Retrieval design](../planning/retrieval.md)
