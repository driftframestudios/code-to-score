---
name: soundcheck-a-model
description: Checks a model change against a fixed musical request, from dispatch through playback and recovery. Applies when reviewing a local adapter, model assignment, tool limit, hosted comparison or evaluation result.
---

# Soundcheck a model

## Contract

- **What:** Follow one requested change from the input through the responsible tool, rule or model to the result a person can use.
- **When:** A change could affect which model runs, what it receives, when it stops, which part changes or whether the player can use the reply in time.
- **Boundaries:** Start with synthetic fixtures and saved decisions. The musician chooses installations, model access, live inputs and which take to keep. Get the account owner’s approval for the specific hosted trial and call limit before spending quota. Keep private briefs, recordings, credentials and raw responses outside reports and Git.
- **Result:** A reviewer can identify who made each choice, reproduce a changed or refused action and confirm the original remains available.

## Establish the execution boundary

Trace the host, model service and each tool separately. A service on loopback has the file and network access of the account running it. A recorded replay verifies the saved decision. Reserve claims about isolation for a verified worker on the reviewed device.

For an approved [worker trial](../../../runbooks/isolation.md), identify the allowed projection, runner identity, resource limits and cleanup owner. Check a refused dispatch with a synthetic input first. Withdraw the grant during startup, then after the reply has started. Look for zero delivery in the first case and zero accepted edits in the second. If cleanup is uncertain, stop further attempts, reconcile the original job and confirm a clean retry before sharing any material.

Return the mode requested and observed, whether data crossed the boundary, the last completed step and the state of the original score. A failed isolated run ends there. Offer recorded playback while the operator reviews the runtime.

## Start with a decision the rules can make

The pattern editor counts its eight pads from 1. A shared link counts from 0. In the first link, the call plays at positions 0, 3 and 6. The reply plays at 1, 5 and 7. Ask for fewer notes with the [local producer](../../../score/producer.py). Run from the project root.

```sh
uv run --locked --extra mcp python -m score.producer --mix 'call=036' --goal space
uv run --locked --extra mcp python -m score.producer --mix 'call=0123456' --goal space
```

Both return `answer_slots: [7]`, two tool calls and zero model calls. In the first case only one shorter rhythm fits. The producer offers position 7 alone for `audition`. In the second, the original already occupies the only gap. The producer returns `ask_musician` with the original settings. Comparing only the notes would miss the difference.

These commands use local rules. To check what happens with a model available, run [the producer tests](../../../tests/test_producer.py) using the [fixture command](references/decisions.md#model-and-tool-calls) with `test_producer.py`. The test runner can receive requests. The same two inputs leave its call count at zero.

## Rules

### Rule: Count requests where they leave the host

The producer reads the mix and compares alternatives through a local Model Context Protocol (MCP) server. A musician requesting a different groove can add a third tool call. A model can rank eligible choices when several fit. Trace the actual sends separately from the allowance, tool calls and variations the browser generates. One generated proposal plus two browser variations counts as a single inference.

### Rule: Test permission at the last point of control

Withdraw access between the model listing and the prompt in a fixture. Count chat requests at the adapter. A pre-dispatch withdrawal must produce zero sends. After dispatch, discard the result if access changed. Keep the prior take available. Report which of those two points the test reached.

### Rule: Keep time and quality separate

Measure from the request to the valid choice and from that same request to the scheduled change. The second interval includes the first. Check the first changed event against the audio clock. A valid reply can miss the intended entry while the browser prepares an instrument. When a comparison concerns preference, match levels, vary the playback order and leave the choice to the listener.

## Operating sequence

1. **Set the comparison.** Fix the request, accepted revision, call, palette, model assignments and target entry. Write down one intended effect and one part that should stay fixed. If the original is unknown, start with the example above.
2. **Follow the changed path.** For a model switch, dispatch, cancellation or limit, use [adapter and producer checks](references/decisions.md#model-and-tool-calls). For search, tool order or a judge, use [trace review](references/decisions.md#tool-traces-and-judges). For a timing or playback change, use [the scheduled result](references/decisions.md#what-reached-the-player).
3. **Escalate only for an open question.** A fixture can establish that the right input reached a test adapter. To measure actual generation, use the [local runner procedure](../../../runbooks/local-models.md) or the [authorized hosted comparison](../../../EVALS.md#optional-cloudflare-measurements). Hold inputs and schema fixed where possible. Report a changed task or choice set alongside any speed difference.
4. **Recheck the accepted state.** Cancel or edit during the affected step. Check that a late answer leaves the current selection intact. Resume with a fresh request on the current revision and grants. Use [Review a proposal](../review-a-proposal/SKILL.md) before keeping a change to the saved score.

## Decide what the model learned from

Use the [paired study](../../../planning/context-study.md) to separate the model’s inputs from the way a collaborator found them. A repository skill can change an agent’s work when it reads the skill. A hosted model sees only the instructions and evidence its caller sends. Save a digest of the approved synthetic request and compare the actual payloads first.

- **Changing a skill** — Keep the tool trace, schema and examples fixed. Change one instruction and count the individual corrections and regressions against policy. A better average can conceal an unsafe approval.
- **Moving a reference** — Compare the validated text from the local catalog, a fresh lookup and a cached lookup. Match the version and digest before using it. Try a stale entry and a missing connection. If the model inputs are identical, repeat the delivery check locally and save the model allowance.
- **Using a free allowance** — Check the account plan, remaining daily usage, model eligibility and the owner’s limit. Reserve room for other visitors and each next request. Count attempts as they leave the host. Stop on a rejection or uncertain eligibility. Report measured tokens and estimated usage separately. Keep the recorded route usable by every contributor.

## Recovery and completion

If the page fails to open, check the printed loopback address first. A working page with a failed browser launch can open in a manual tab. A model listing establishes availability. A completed soundcheck also needs a validated reply. Follow [startup and model setup](../../../AGENTS.md#check-startup-from-a-terminal) if either step fails.

Hand over the command and revision, evidence type, expected and observed action, actual request count, first changed event or stop reason and restored state. State which timing or listening question remains. Reopen the comparison when an adapter, input contract or deadline changes the decision.
