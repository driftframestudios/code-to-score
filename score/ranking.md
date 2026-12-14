# Which search keeps the pickup?

Run `uv run --locked python -m score.ranking` with [SQLite FTS5](../docs/setup.md#check-the-interpreter-and-search). Open `rehearsals/ranking/listen.wav`. Listen for a glass note just before the second bar, at **1.75 s** in the first clip and **10.25 s** in the second. The same clips repeat in reverse order at 17 and 25.5 seconds. Decide which take leaves the entrance you want.

The command replaces the WAV and `report.json` in that folder. It uses local NumPy and SQLite, leaves the saved score intact and keeps [phrase search](search.md) unchanged.

## Follow the last eighth

The request combines “push two-step answer” with a selected rhythm whose first and last attacks fall on eighths 1 and 7, counting from zero. The first three results include the right bar. **Choosing the first result loses the pickup.**

| Take | Selection | Source | Eighths played in bars 9–10 of Window Seat |
| --- | --- | --- | --- |
| A | Highest combined rank | Bar 49 | 1, 3, 6 |
| B | First result in the shortlist with both requested attacks | Bar 57 | 1, 2, 5, 7 |

The two patterns also differ in the middle. The [arranger](suggestion.py) borrows their timing and keeps the guitar and destination chords. The [listening comparison](compare.py) follows each proposed pair with unchanged bars 11–12 and matches stereo RMS across clips. A listener chooses the take.

## Choose a route

Use ordered lookup for a selected passage, symbol or pair of attacks. Start with word search for a description. The vector experiment adds a useful question for future recordings. Can it find a paraphrase that the same descriptions and a simpler word search miss?

| Search | Plain recall at 3 | With context | First correct pickup with context | Correct abstentions with context |
| --- | ---: | ---: | --- | ---: |
| BM25, all words | 5/8 | 5/8 | Miss | 1/2 |
| BM25, any word | 6/8 | 7/8 | 2 | 1/2 |
| Structured | 6/8 | 6/8 | 1 | 2/2 |
| Local vectors | 6/8 | 5/8 | 2 | 1/2 |
| Rank fusion | 7/8 | 8/8 | 2 | 1/2 |
| Check the fused shortlist against the selected notes or attacks | 7/8 | 8/8 | 1 | 2/2 |

Each of the eight answerable requests has equal weight. Its recall is the share of relevant passages among the first three distinct results. Here every request found all or none of its relevant passages. The other two requests ask for a missing instrument and a missing order of repeated notes. The report records their abstentions separately.

- **Words.** For “leave room for the second half,” the target phrases at 89 and 93 have their last attack by the midpoint. Adding a timing description helped both vectors and any-word search recover both. The query shares the word “room” with that description.
- **Order.** The ending G B D E crosses a bar line at note offsets 6–9. Adding descriptions moved it from third to fourth in vector search. G B E D fell from second to fifth. The ordered scan found both first, and also found G B D E when requested two semitones higher.
- **Empty result.** B D E B shares pitches with B E D B. Only the order check rejected the wrong sequence in the fused shortlist.

## Replay the measurements

[The fixed cases](ranking.py) use eight reviewed sources from [the library](library.py). Every variant of each song stays in the evaluation set. The projection learns its vocabulary and axes from eligible source descriptions and notes alone. The requests and expected spans stay outside that fit. These hand-authored cases test specific failures. New musical styles need independent judgments before choosing a default.

Each source contributes one passage except the twelve-note ending. Its four-note windows advance one note at a time. Each key names a source and a half-open note range. A repeated window gets one vote per route. The report records source digests, index generations, query inputs, accepted spans, rankings and costs. The player checks the source digest and grant again before preparing each offer.

- The plain index uses the operation, summary and MIDI tokens. The [context comparison](https://www.anthropic.com/research/contextual-retrieval) adds the source's sound description, the first and last onset, and “room after the midpoint” for a phrase ending by eighth 4. A fixed rule writes this text.
- [SQLite FTS5](https://www.sqlite.org/fts5.html#the_bm25_function) ranks quoted terms by ascending BM25. The structured route compares a symbol, attack endpoints or the ordered MIDI values. Only the transposition request allows one constant pitch shift.
- The local model uses [latent semantic analysis](https://scikit-learn.org/stable/modules/decomposition.html#truncated-singular-value-decomposition-and-latent-semantic-analysis). It projects term frequencies weighted by smoothed inverse document frequency onto six singular axes. It L2-normalizes float64 vectors and scans all eligible rows for positive cosine similarity. Scores tie at ten decimal places. Source keys break ties. Unknown vocabulary alone yields an empty list.
- [Reciprocal rank fusion](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) adds 1 / (60 + rank) for the all-words, structured and vector routes, starting at rank 1. The checked route keeps only hits satisfying an explicit musical or symbol constraint in the top three. A passage outside the shortlist stays out.

In one local run with NumPy 2.5.5 and SQLite 3.53.1 the context passages and FTS index took 235 µs to build. Fitting the projection took another 193 µs. SQLite used 24,576 logical bytes. The vectors occupied 768 bytes and their axes and weights 5,040 bytes. For the pickup the median and 95th percentile were 1.0 and 1.1 µs for the structured scan, 21.9 and 22.3 µs for checked fusion.

Each query and route gets 31 warm calls after tokenization. The report measures peak traced allocations in a separate call. These figures exclude playback and omit some native allocations, including SQLite's internal buffers. Treat them as local measurements. The same machine can give different times on another run.

Rebuild from eligible sources after a permission, phrase, tokenizer or model change. Bump the model version when changing the transform. Refit both arms and compare the same cases before adopting new vectors. An exact scan costs O(passages × dimensions) before sorting. Consider an approximate index when measured search latency exceeds the response budget on the intended catalog. Compare recall, wrong attacks, memory, rebuild cost and revocation delay against an exact scan before switching.

[Retrieval design](../planning/retrieval.md) · [Return to Code to Score](../README.md)
