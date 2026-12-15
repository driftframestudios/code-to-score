---
name: soundcheck-a-model
description: Review a local inference adapter, model switch or multi-model arrangement when identity, timing, interrupted work or audible ownership could change. Compare one synthetic request before sharing a musician’s phrase.
---

# Soundcheck a model

## Contract

- **What** — Trace one musical choice from an approved local model to a playable take.
- **When** — A change affects discovery, dispatch, identity, a preset, a response limit or which model owns a part.
- **Boundaries** — Work with fixtures first. The musician chooses downloads, live inputs and the take to keep. Keep the loopback route separate from hosted inference.
- **Result** — Another reviewer can reproduce a changed note or rejected request and recover the original arrangement.

## Choose one prediction

Ask the next reviewer to predict one edit before giving them the result. In [the assignment example](../../../score/inference/session.py), change the bass owner from B to A. Keep the drum owner fixed. Run the command in a scratch copy.

```sh
uv run --locked --extra local python -B -m unittest discover -s tests -p test_inference.py -v
```

Both parts now use House. The original assigned Two-step to bass. Restore the example and rerun. A test counting two parts would miss the swap. For a version change, try the preset example instead. Replace the final `a.name` with `b.name`. Which model moves to the front and which old identity leaves? See [Teach a Python decision](../teach-a-python-decision/SKILL.md).

## Follow one handoff

| Changed behavior | Evidence to collect |
| --- | --- |
| Discovery | Compare the displayed model with the local listing. Check whether the runner supplies a digest or only metadata. A changing timestamp can describe the request itself. |
| Authorization | Withdraw the grant as the listing returns. Count calls at the chat transport. A discarded answer alone cannot show that the brief stayed private. |
| Timing | Measure the same phrase cold and warm. Include queue time. Compare the result with the target room’s actual deadline. |
| Assignment | Check each part in the credits, then compare its attack with the stable neighbor. A shared owner receives one request for that ensemble. |
| Recovery | Change a step during generation. Verify the new call stays audible. Cancel and retry. A failed soundcheck must preserve the saved selection. |

## Separate startup from inference

A browser launch, a page load and a model reply each have a different check. Start with the printed address. Request that exact loopback URL while the server runs. A browser error alongside a working player calls for a manual tab or `--no-browser`. A refused connection calls for the startup message and selected port. Once the instrument appears, compare the runner listing and the approved test bar.

For a launcher change, simulate a declined desktop request and verify that the correct address remains available. On a second port, try the player with the runner idle. Keep the model check for work that reaches the runner.

## Prove the last allowed call

Name the requested outcome and the last useful step. In the `TurnRunner` example in [session.py](../../../score/inference/session.py), change only `comparison=True` to `False` in a scratch copy. Predict which reservation will stop. Run `uv run --locked --extra local python -B -m unittest discover -s tests -p test_inference.py -v`, inspect the first difference and restore the example.

Then count real dispatches against a fake transport. Force a second send before the deadline, including a lost response. Check that only one chat reaches the runner, the musician keeps the current take and a fresh request works. A fixed comparison or an explicit evaluation may repeat a phrase on purpose. For an autonomous host, stop on a repeated state or an exhausted shared allowance. See [Stop at a decision](../../../runbooks/coordinate.md#stop-at-a-decision).

## Finish the rehearsal

Use the nearest check that could expose the mistake. Cross into the browser when a control, an audio buffer or a stale tab owns the effect. Run the suite before submitting shared gateway changes. Report fixture and live evidence separately. Preserve only the commands, public model names where appropriate, limits and musical results. Keep raw responses, private briefs, machine paths and recordings outside Git.

Follow [the local model runbook](../../../runbooks/local-models.md) for a live comparison. Use [Review a proposal](../review-a-proposal/SKILL.md) for score changes and [Rehearse a change](../rehearse-a-change/SKILL.md) for an audible timing difference.

## Check variation at the speakers

Use [the fixed call](../../../EVALS.md) before adding model requests. Ask a second reviewer to predict which attack changes when only one gap remains. Compare answer slots, then pitch, voice and timing. A different setting can yield the same rhythm. Keep the same bass assignment for both takes. Record the model decision separately from the takes built in the browser. Offer the musician the original and the alternative in either order.

## Check a response against the phrase

Start with `uv run --locked python -m tools.five_takes`. Predict which of the two Night dye takes changes the drums. Inspect the kick slots and pitches separately. In a scratch copy, change the contour in the small `score/mix_trace.py` example. A passing count can hide a reversed melody. Run the focused test, restore the example and check it again.

```sh
uv run --locked --extra mcp python -B -m unittest discover -s tests -p test_mcp_mix.py -v
```

For a fresh comparison, record the supplied call and palette, provider and model, schema path, timer boundaries and the first changed note or drum. Report a cold model load separately when measured. A repeated answer can be a good fit. Ask a listener to compare both orders before ranking the choices. Keep the audio clock independent of model time and leave publication to the musician.

## Follow four notes across the bar line

Use [the composed drop comparison](../../../EVALS.md#check-a-composed-drop) when changing a provider, sampling or playback. Predict the last note before listening. On a shared Turnaround mix, ask the mix server for `read_drop(bar=8, approach=69)`. Expect a one-semitone fall to MIDI 68. Keep the original key, call, drums and seed fixed when comparing two phrases. A muted Answer skips the request. Muted drums narrow the available transitions.

Keep the model plan fixed for a playback comparison. Change only the length or style. On a two-bar drop, pause just after the second downbeat and resume. Which notes should still ring? Compare the actual first bar’s release against the written answer it displaced. Report the model choices, scheduled audio and listening judgment separately.

Inspect the relative notes the model supplied, the fitted attacks the browser scheduled and the pickup into the next chord. Listen for a clipped repeat that delays a passing note. Check the unaltered following bar separately. A late reply belongs on an available downbeat. A canceled one leaves the original loop intact. Repeat should cost zero new calls. Report the provider, changed beat and recovery. Keep raw prompts and private mixes in the session.

## Check a producer at the decision point

Start with [one Free Play turn](../../../runbooks/coordinate.md#try-a-different-reply-in-free-play). Predict the reply slots and the two tool calls. Press Enter at review. Compare the returned link to the original mix. On a fresh turn, request a groove and check the third tool call. A single fitting rhythm takes zero generations. Keep any listening pause inside the original deadline.

For an editable check, change the last groove in the `Turn` example in `score/producer.py` to a different groove in a scratch copy. Predict whether the previous rhythm counts as a repeat. Run `uv run --locked --extra local --extra mcp python -B -m unittest discover -s tests -p test_producer.py -v`, then restore and repeat. Keep cancellation and model changes in the integration tests. [Separate listener preference from request matching](../../../EVALS.md#hear-a-transition-on-your-own-mix) before suggesting a provider switch.
