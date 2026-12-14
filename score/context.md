# Choose what the arranger receives

Inspect the selected bars before asking for a take. The recorded arranger can borrow a glass rhythm. Your guitar, chords and backing stay in place.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.context sparse --base 0
uv run --locked python -m score.context sparse --base 0 --limit 800
```

Use the current revision from status. At the full budget you can compare bars 93 and 89. The smaller budget leaves room for the highest ranked example, bar 93. The terminal lists the omitted source separately. The limit covers compact UTF-8 plus 256 bytes reserved for a reply. The operation, track restriction, score and selected chord pair take priority. A model adapter would also need its own token budget.

## Hear the pickup from hybrid search

Try both searches at bars 9–10 on the written score. Start with the default preference. If you saved a choice, use `--forget` to clear it when you want the original comparison.

```sh
uv run --locked python -m score.context push --base 0 --retrieval hybrid --preview lift
uv run --locked python -m score.context sparse --base 0 --limit 800 --retrieval hybrid
```

Open `rehearsals/window-seat-v1/preview-lift.wav` at 16 seconds. Bar 57 contributes eighths 1, 2, 5 and 7. The glass pickup lands at 17.75 and 19.75 seconds. Bar 49 plays 1, 3 and 6. The guitar and destination chords stay in place. If that rhythm already plays there, choose another pair for the preview.

**Lexical** is the default. It ranks the mood word with SQLite BM25. **Hybrid** combines that order with a local vector search for the mood and its [musical brief](briefs.py). For sparse at 800 bytes, lexical packs bar 93 alone. Hybrid packs bar 89 instead. Its two attacks land on 1 and 4, leaving eighths 5 through 7 open.

The [hybrid ranker](hybrid.py) fits a fresh TF-IDF projection using singular value decomposition on approved passages. With two eligible phrases, at most two axes contribute. The vectors encode words and pitch tokens. This query supplies words alone. [Reciprocal rank fusion](ranking.md#replay-the-measurements) combines both lists before the arranger checks the timing.

- **Push** favors attacks that start at 1 and end at 7.
- **Sparse** favors two attacks starting offbeat and ending by 4.
- **Together** requires every selected guitar attack and favors the fewest extras. A silent guitar leaves this search empty.

An explicit **space** or **motion** preference puts attack count first among eligible results. The terminal shows the final order, individual ranks and timing evidence. The local rule selects the first example that fits the packet. A model receives the same compact fields as before. Rank details stay in `packet.ranking` on the host.

To predict a different ending, change the allowed sources in the [Python example](hybrid.py) from `{49, 57}` to `{49}`. Which eighth now ends the phrase? Run `uv run --locked python -B -m unittest discover -s tests -p test_context.py -v` in a scratch copy, then restore the example.

## Remember a choice

```sh
uv run --locked python -m score.context sparse --base 0 --remember space --preview air
uv run --locked python -m score.context sparse --base 0 --remember motion
uv run --locked python -m score.context sparse --base 0 --forget
```

Open the first WAV at 16 seconds. **Space** favors the eligible rhythm with fewer attacks, so you hear the single answer from bar 93. **Motion** favors more attacks. Forget removes that saved choice. Try `--bar 11` to see the new chord pair. Use a fresh preview name for a different take. The editor can [keep it](session.md#keep-a-reviewed-take) after listening.

Only an explicit choice saves a preference in the local project's session database. The host supplies the session, collection, project and grants to [Selection](context.py). A project uses its own score database. Keep one selection per session. Finish or cancel its current preview before starting another.

Each request rebuilds its evidence from the [current collection](library.md). Both routes check the project, source grant and written digest before ranking. Use `Selection(db, library, retrieval="hybrid")` to opt in. Call `selection.check(packet)` on that same selection and session thread before dispatch and after a delayed reply. A change of revision, permission, library version or preference calls for a fresh review. The adapter receives the selected facts and eligible rhythms. The printed request, worker output and search results stay transient. Named previews follow the session’s retention rules.

This rehearsal uses a deterministic arranger. The [optional model example](../planning/local-reply.md) runs separately.
