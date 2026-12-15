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

## Stop at a decision

Decide what counts as done before sending the phrase. Play the first valid preview. For a requested comparison, give the musician the original and the promised alternatives. Keep the outcome separate from the musical loop, which can keep playing on its own.

| Path | Work allowed | Return control |
| --- | --- | --- |
| Free Play, Arrangement, drop, Duet, Voicing or soundcheck | One local generation per request. The hosted studio also budgets one per ordinary request. | Present the answer or the manual controls. A drop plays for one bar. |
| Listening | Two roles on one request | Return the two takes together. One failed role ends the comparison. |
| Local model desk | Compare uses two distinct models. Assign each part calls each distinct model once, up to five. Each model gets 15 seconds and the group shares 30. | Keep the previous take if the group runs out of time. Quick reply and backing are separate requests, one per role. |
| Evals Lab | One, two or three trials chosen by the musician | Stop at the requested count, cancellation or a failed trial. Count repeated successes as evidence. |
| Window Seat coordinator | Up to five work steps in 45 seconds. A search, each proposal, the render and the handoff each cost one step. | Allow one repair for a rejected candidate. Stop on a repeat, second rejection, changed access, cancellation or an expired budget. |
| Free Play MCP client | For a rhythm, call `read_mix` and `compare_replies` once each. A requested band change can use one `try_arrangement`. | On `audition` return links. On `ask_musician` ask which constraint can change. The client owns this limit. |

A controller outside the studio can start new requests. Give the whole task one shared allowance. Charge a step **before** starting a model, tool, retry or delegated worker. Use the same remaining time and counts after a handoff. Reserve time for cleanup. When parallel work starts, reserve its calls together or serialize admission.

For a host that plans its own steps, track the revision, operation, selected parts and normalized choices together. If a state recurs before any new evidence, stop. This catches A → B → A as well as a direct repeat. Leave the last accepted take in place. Ask one specific question, such as “Can I move the guitar off beat four?” Record the stop reason and counts. Start a new turn on the musician’s next request.

## Recover a turn

- A new request on one [coordinator](../score/orchestrator.md) supersedes the earlier request in that lane. Use separate lanes for independent proposals. Keep the accepted backing on the player’s own clock.
- When a reply arrives after cancellation, discard it. When a revision or permission changes, read the current score and active grants before making a fresh proposal.
- If the provider stops, return the recorded option under its own name. Identify how each take was made. If a keep receipt goes missing, replay the same approved command with the original name, base and editor.
- For a timing rehearsal, choose **Who plays next?** and delay one voice. Those worker times are simulated. To report actual inference timings, use the [measurement notes](../planning/engineering-evidence.md).

[Service blueprint](../planning/ai-systems-service-blueprint.html) · [Other rehearsals](README.md)
