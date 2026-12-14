# Rehearse with a musician’s local model

Start with [the soundcheck](../docs/local-models.md). Identify the runner the musician wants, the approved model, the phrase you may share, the tracks you may edit and the starting revision. Keep installation, inference and accepting a take separate. Use synthetic inputs until the musician chooses a phrase.

For a terminal rehearsal, use `uv run --locked --extra local python -m score.live --no-browser --no-runner`. The studio still builds and serves the players. Leave off `--no-runner` when the musician wants the launcher to manage an installed Ollama. Check the printed address before opening a player. Stop only the session you started.

## Inspect before asking

```sh
uv run --locked --extra local python -B -m unittest discover -s tests -p test_inference.py -v
uv run --locked --extra local python -m score.gateway ready
```

The first command uses fixtures. The second checks the selected runner's listing. A passing lookup establishes availability. A soundcheck adds an actual model reply. When the musician changes runners in Free Play, reopen other rooms before asking for another take. For an explicit one-command Ollama override, see [Choose another model](../score/gateway.md#choose-another-model).

## Arrange a controlled comparison

Start the studio. Test two approved models. In Free Play, choose Glass and tap steps 1, 4 and 7. Ask for a bright rising answer on the offbeats. Keep the playback start, volume and palette fixed. Record each model's role, reported identity type, elapsed time and first changed step. Keep personal briefs and machine paths out of reports.

For a split arrangement, assign bass to B and drums to A. Check the displayed bass rhythm, then solo the parts by muting their neighbors. Restore the previous arrangement. If the musician wants to keep the routing, save the setup for Glass. A saved setup restores the assignments for a future request. The mix link preserves the audible settings.

Cancel a pending answer or edit a step. The changed call owns the next request. A stale tab needs a refresh. Keep the musician's current loop intact and explain how to retry. Use [the proposal review](../.agents/skills/review-a-proposal/SKILL.md) before a separate score change.

For a handoff, distinguish a live model from an in-memory fixture and a catalog fingerprint from a weight digest. Share the scope, result and remaining listening question. [Soundcheck a model](../.agents/skills/soundcheck-a-model/SKILL.md) covers provider changes and replay.
