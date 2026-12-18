# Rehearse with a musician’s local model

Start with [the soundcheck](../docs/local-models.md). Identify the runner the musician wants, the approved model, the phrase you may share, the tracks you may edit and the starting revision. Keep installation, inference and accepting a take separate. Use synthetic inputs until the musician chooses a phrase.

For a terminal rehearsal, run `uv run --locked --extra local python -m score.live --no-browser --recorded-only`. Open the printed address and try a recorded example or Quick mix. For live inference, follow the owner’s [runner setup](../docs/local-models.md#start-with-the-qwen-reference). If the owner chooses launcher-managed Ollama, run `uv run --locked --extra local python -m score.live`. Stop the session you started.

Choose `--no-runner` for an operator-managed service. This enables live discovery and requests. For a session with a prepared isolated Ollama image, use the [separate model procedure](isolation.md#isolate-ollama). Describe tool and model permissions separately in the handoff.

## Inspect before asking

### Check the adapter with fixtures

```sh
uv run --locked --extra local python -B -m unittest discover -s tests -p test_inference.py -v
```

Use this result for a fixture-based adapter check. Continue to the runner when the task calls for local model evidence.

### Check the chosen runner

After you start the owner’s chosen runner, check the selected model’s identity and readiness.

```sh
uv run --locked --extra local python -m score.gateway ready
```

Run the browser soundcheck with approved synthetic input when you need evidence of a live reply. Use **Play test bar** for playback. When the musician changes runners in Free Play, reopen other rooms before asking for another take. For a one-command Ollama override, see [Choose another model](../score/gateway.md#choose-another-model).

### Recover the first blocked step

- **Page delivery** — Open the exact printed address on the studio machine. Use the [startup checks](../docs/setup.md#fix-local-startup) for a port conflict, a missing Python extra or silent playback.
- **Runner and model** — For a native service, check its catalog and let the approved model finish loading. For an isolated service, verify the worker and model image, then try a synthetic soundcheck. Use the [model recovery steps](../docs/local-models.md#resolve-a-model-setup-problem) for authentication, capacity or a changed selection.
- **Reply and playback** — Read the [request code](../score/diagnostics.md#choose-a-recovery-step) and record the first blocked stage. Respect any retry interval. Retry an approved synthetic soundcheck after the stage recovers, or use the recorded example and keep the existing arrangement.

Return the command, execution mode, first blocked stage, and the evidence it produced. Include any remaining question about playback. Use [terminal diagnostics](../score/diagnostics.md#read-the-terminal-diagnostics) when the picker status is too broad. Keep private input and raw logs on the owner’s machine.

## Arrange a controlled comparison

Start the studio. Test two approved models. In Free Play, choose Glass and tap steps 1, 4 and 7. Ask for a bright rising answer on the offbeats. Keep the playback start, volume and palette fixed. Record each model's role, reported identity type, elapsed time and first changed step. Keep personal briefs and machine paths out of reports.

For a split arrangement, assign bass to B and drums to A. Check the displayed bass rhythm, then solo the parts by muting their neighbors. Restore the previous arrangement. If the musician wants to keep the routing, save the setup for Glass. A saved setup restores the assignments for a future request. The mix link preserves the audible settings.

Cancel a pending answer or edit a step. The changed call owns the next request. A stale tab needs a refresh. Keep the musician's current loop intact and explain how to retry. Use [the proposal review](../.agents/skills/review-a-proposal/SKILL.md) before a separate score change.

For a handoff, distinguish a live model from an in-memory fixture and a catalog fingerprint from a weight digest. Share the scope, result and remaining listening question. [Soundcheck a model](../.agents/skills/soundcheck-a-model/SKILL.md) covers provider changes and replay.
