# Coordinate two answers to a phrase

Start with a single arranger. Bring in a second one when the musician wants to compare two independent ideas. Ask one agent for more space before the guitar enters and another for a pickup into the next bar. A third person or agent can compare the results without permission to edit the score.

For a deadline or a missing note, [trace the reply from the source to the speaker](../planning/inference-and-music.md). Replay the same input with an eligible source removed and record what the listener hears.

## Separate the jobs

| Owner | Receives | Returns |
| --- | --- | --- |
| Coordinator | Track, permitted bars, revision, protected parts, source access and deadline | Two distinct request IDs and one reference render |
| Each arranger | The permitted phrase and one musical intention | A proposed rhythm, source bar and one predicted change |
| Listener | Two level-matched clips in an undisclosed order | A preference, a tie or a reason to keep the original |

Start with `uv run --locked python -m score.workers` for the [scripted comparison](../score/workers.md). Listen before reading the reveal. For separate coding agents, use the same source revision and independent scratch directories. For a local model, follow the [gateway checks](../score/gateway.md) and verify the approved model identity. The coordinator owns the shared session. Give workers only the inputs each needs.

## Compare two live proposals

Run `uv run --locked python -m score.ensemble bridge --base 0 --review` on a fresh session. The [two-arranger command](../score/ensemble.md) gives each worker a separate shortlist and a shared deadline. Compare the last eighth before staging a take. Add `--model` with the optional packages for two real requests through the same gateway.

## Replay the handoff

These commands assume a fresh session. Use the current revision from status and new proposal names on later visits. This example runs two independent recorded requests in sequence. The coordinator can also compare suggestions developed in parallel.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.session render --revision 0
uv run --locked python -m score.orchestrator space-a sparse --bar 9 --base 0
uv run --locked python -m score.orchestrator pickup-b push --bar 9 --base 0
uv run --locked python -m score.session status
```

Compare bars 9 and 10. At 17.75 seconds check whether the glass enters. Trace the [choice of source](../score/trace.md) if you expected another answer. Check both names against the same accepted revision. Give the editor the two previews and the original. Only the editor can choose to [keep a named take](../score/session.md#keep-a-reviewed-take).

## Recover a turn

- A new request on one [coordinator](../score/orchestrator.md) supersedes the earlier request in that lane. Use separate lanes for independent proposals. Keep the accepted backing on the player’s own clock.
- When a reply arrives after cancellation, discard it. When a revision or permission changes, read the current score and active grants before making a fresh proposal.
- If the provider stops, return the recorded option under its own name. Identify how each take was made. If a keep receipt goes missing, replay the same approved command with the original name, base and editor.
- For a timing rehearsal, choose **Who plays next?** and delay one voice. Those worker times are simulated. To report actual inference timings, use the [measurement notes](../planning/engineering-evidence.md).

[Service blueprint](../planning/ai-systems-service-blueprint.html) · [Other rehearsals](README.md)
