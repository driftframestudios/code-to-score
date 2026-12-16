---
name: review-a-proposal
description: Checks whether a human or AI proposal fits the current score and permissions. Applies before preview, acceptance or retry, especially when a reply is late, a grant changes or two editors work from the same revision.
---

# Review a proposal

## Contract

- **What** — Trace a proposed change to its source, permitted effect and editor decision.
- **When** — A client suggests an edit, a musician compares takes or a contributor needs to recover an interrupted handoff.
- **Boundaries** — The musician chooses the source material and the take to keep. Permission to preview ends before acceptance. Start with recorded inputs. [A live model check](../soundcheck-a-model/SKILL.md) needs its own authorized input and provider.
- **Result** — The editor can compare a named preview to a known base, or see why the operation stopped and which version still plays.

## Identify the decision

Ask which score and revision the editor heard, which bars and tracks may change, which parts should stay fixed and when the change should enter. Record the approved source set and deadline. Keep an unclear request at the comparison stage.

| Input | What the reviewer can offer |
| --- | --- |
| [Free Play mix](../../../score/stdio.md#try-another-free-play-arrangement) | Compare the returned links against the shared settings. A link represents the supplied mix. The musician’s open tab can contain later edits. When the tool returns `ask_musician`, ask which constraint can change. |
| [Saved Window Seat project](../../../score/session.md) | Check the current base with `uv run --locked python -m score.session status`. The arranger can propose pluck positions for a pair of bars. The [MCP server](../../../score/stdio.md#hear-a-proposed-window-seat-change) offers a preview only when the editor supplies a take name at launch. The session stores rhythms. A model’s level or attack settings need a separate record for replay. |
| [Transposition sketch](../../../score/tools.md) | Show the changed pitches. The sketch leaves the saved rhythm intact. Ask which instrument should receive the idea before proposing an edit. |

## Rule: Check the effect at each handoff

1. **Before dispatch**, check the active selection and source grants. Use the [tool registry](../../../score/tools.py) to check operation, arguments, effect and remaining time. Reserve attempts within [the current turn](../../../runbooks/coordinate.md#stop-at-a-decision). Treat the reply as data and pass validated parameters to trusted functions.
2. **Before rendering**, apply the route’s size and expansion limits. Check that the selected record belongs to the permitted search results. Compare the proposed events against the requested effect. A well-formed source ID alone says little about the change.
3. **Before offering a preview**, confirm that the request still owns the lane, the deadline holds and the base and grants still match. Discard cancelled or superseded work. A late musical entry can use a later opening only if the proposal remains valid and the timing fits the request.
4. **At acceptance**, identify the exact take, base and editor. Obtain approval of that preview before applying it. A review score or an automated judge can flag an issue. The editor makes the decision.

## Try a recorded proposal

Run from the root of a fresh scratch checkout. These [coordinator commands](../../../score/orchestrator.md) create local session files and two WAVs. Start with revision 0 and an unused name. Keep existing projects in their own folders.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.session render --revision 0
uv run --locked python -m score.orchestrator quiet sparse --base 0 --bar 9
uv run --locked python -m score.session status
```

The recorded choice borrows the rhythm from bar 89. In bars 9–10, the plucks change from eighths `(1, 4, 7)` to `(1, 4)`, counting from zero. Compare the missing attacks at 17.75 and 19.75 seconds. The guitar keeps its rhythm. Status should show revision 0 and a preview named `quiet`.

For a refusal, consider the same starting revision with a request to double the guitar at bar 41. The guitar rests there. [The proposal check](../../../score/suggestion.py) requires at least one guitar attack before testing whether the source covers every attack. Otherwise an empty set would pass the subset test and the arranger could add a solo. The direct check reports the missing guitar. The recorded coordinator tries one repair and reports a repeated answer. In both cases expect the same revision and no new preview. Ask for a pair that includes guitar.

## Rule: Separate a stale proposal from a lost receipt

In [the session store](../../../score/session_store.py), `keep` looks for a matching receipt before checking whether the base is current.

- **A new decision on an old base.** Given two proposals on revision 0, when the editor keeps one, the other needs a fresh preview on revision 1. This applies even across tracks. Both previews included the whole score.
- **A missing confirmation.** Given an approved keep whose reply was lost, when the editor requests recovery, retry the exact approved command with the same name, original base and editor. A recorded success returns its original revision even if another edit has advanced the project. Read status separately for the latest revision.

For a conflict, check [the session tests](../../../tests/test_session.py) with `uv run --locked python -B -m unittest discover -s tests -p test_session.py -v`. They exercise recovery on temporary databases. For an interrupted render, check status before retrying. A completed preview can still await review. A rolled-back preview needs a fresh comparison.

## Completion

Return the base, proposed effect, first changed beat, protected part and replay route. For a refusal, identify the step that stopped, its reason and the smallest change that would allow a fresh request. Share synthetic examples and relative commands. Keep private recordings, prompts, database contents and local paths in the session.
