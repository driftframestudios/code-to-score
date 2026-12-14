# Choose what the arranger receives

Inspect the selected bars before asking for a take. The recorded arranger can borrow a glass rhythm. Your guitar, chords and backing stay in place.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.context sparse --base 0
uv run --locked python -m score.context sparse --base 0 --limit 800
```

Use the current revision from status. At the full budget you can compare bars 93 and 89. The smaller budget leaves room for the highest ranked example, bar 93. The terminal lists the omitted source separately. The limit covers compact UTF-8 plus 256 bytes reserved for a reply. The operation, track restriction, score and selected chord pair take priority. A model adapter would also need its own token budget.

## Remember a choice

```sh
uv run --locked python -m score.context sparse --base 0 --remember space --preview air
uv run --locked python -m score.context sparse --base 0 --remember motion
uv run --locked python -m score.context sparse --base 0 --forget
```

Open the first WAV at 16 seconds. **Space** favors the eligible rhythm with fewer attacks, so you hear the single answer from bar 93. **Motion** favors more attacks. Forget removes that saved choice. Try `--bar 11` to see the new chord pair. Use a fresh preview name for a different take. The editor can [keep it](session.md#keep-a-reviewed-take) after listening.

Only an explicit choice saves a preference in the local project's session database. The host supplies the session, collection, project and grants to [Selection](context.py). A project uses its own score database. Keep one selection per session. Finish or cancel its current preview before starting another. Each request rebuilds its evidence from the [current collection](library.md). A change of revision, permission, library version or preference calls for a fresh review. The adapter receives the selected facts and eligible rhythms. The printed request, worker output and search results stay transient. Named previews follow the session’s retention rules.

This rehearsal uses a deterministic arranger. The [optional model example](../planning/local-reply.md) runs separately.
