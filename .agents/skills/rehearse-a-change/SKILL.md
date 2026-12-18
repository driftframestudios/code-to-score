---
name: rehearse-a-change
description: Traces a programming edit from a score or player to one observable result. Applies when event order, shared parts, tempo, queued playback or a film cue could change.
---

# Rehearse a change

## Contract

- **What** — Compare one proposed edit to the accepted version and replay the original.
- **When** — A contributor needs to know which event changes, where the change first reaches a listener or whether another part changes with it.
- **Boundaries** — Work on a copy of the score or a separate browser draft. Preserve the accepted take and the [pinned film sources](../../../film-sources/README.md). The editor chooses what to keep.
- **Result** — Another contributor can reproduce the first difference, check a neighboring event and recover the original.

## Start with a prediction

Identify the source revision, piece, affected track and bars. A player can hold a draft in a tab while the checkout still contains the written score. Establish which one the editor means. If the draft is missing, ask for the saved selection or use a labelled fixture to investigate the mechanism.

Give the reviewer the input and one operation. Ask them to predict the first changed event and a nearby event that should stay fixed. For a function with a small result, [start with an executable docstring](../teach-a-python-decision/SKILL.md). For wording alone, read the caption in place.

## Rule: Follow each use of a shared part

A name can refer to the same part several times. Find the object the player reads and when it takes a copy. Edit one reference for a single occurrence. Change the definition only when the request covers every use. Keep repeated notes and the order of simultaneous events in the comparison.

In [the example score](../../../scores/night-train.json), `closed` applies an echo and then cuts off later events. `open` cuts first and then adds the echo. What happens if just the first section ends with `open`? Run this from the repository root. It edits an in-memory copy of the bundled example.

```sh
uv run --locked python -B - <<'PY'
import json
from pathlib import Path
from score.compose import arrange

plan = json.loads(Path("scores/night-train.json").read_text())
parts, form = plan["parts"], plan["form"]
before = arrange(parts, form).notes
parts["platform"]["then"][-1] = "open"
after = arrange(parts, form).notes
print([(n.step, n.voice, n.pitch) for n in after if 24 <= n.step < 32])
print(tuple(n for n in after if n.step != 28) == before)
PY
```

Expect `[(25, 'glass', 73), (28, 'glass', 73)]` and `True`. The first note stays at step 25. Its echo now reaches step 28, seven seconds into this score. The rest of the ordered events match. Editing the definition of `closed` would also change its later uses. For a listening check, [render the two versions separately](../../../runbooks/arrange.md#arrange-a-longer-answer).

## Rule: Check the clock that owns the result

| When the edit reaches… | What to compare |
| --- | --- |
| A tempo or meter change | State the tempo unit, meter and sample rate. At 120 quarter notes per minute, seven eighths take 1.75 seconds and eight take two. [The Python clock](../../../score/clock.py) rounds absolute boundaries once. At 113 BPM and 48 kHz, the two 7/8 bars span 89,204 and 89,203 frames. Repeating the rounded first length adds a frame. |
| A live edit | Record the time the replacement buffer was ready. In [the two-bar player](../../../docs/transport.md#check-an-interruption), an edit ready less than 90 ms before a downbeat waits another bar. Check the sounding bar, the committed downbeat and the next eligible change after pause and resume. |
| A film | Map the source time to the selected cut. In the [Afterglow edit list](../../../score/afterglow.py), Social keeps the first 12 seconds and resumes at second 36. The drum return at second 44 of the source lands at second 20 of the cut. Inspect the decoded sound and both adjacent frames. Check whether the cue also reads with sound off. |

## Check what the listener received

For a retry at the same path, read the first result before requesting the second. For separate outcomes such as a stale proposal and a deadline, give each a fresh destination. A file left by the first trial can hide a missed write in the next one. Check the reference itself at a sounding cue before comparing the bytes. See the [fallback rehearsal](../../../tests/test_trace.py).

When considering a shorter test suite, time the setup separately from the assertion. Share a read-only input within a test class when construction dominates the cost. Keep edits, output files and session state independent. Run the tests in reverse order and introduce one predicted fault in a disposable copy. [Compare what each test catches](../../../planning/test-evidence.md) before retiring a check.

## Recover and hand over

Replay the original from the same inputs. If its events differ, check shared references and generator consumption. If only the audio differs, check random seed order, prior release tails and the scheduled buffer. If those match, [audition the voicing](../audition-a-palette/SKILL.md) when clarity is still in question.

Give the next reviewer the source revision, command or gesture, one edit, expected and observed positions, and the restored result. State whether the evidence came from events, rendered samples, browser scheduling or a listening session. Stop at the first layer that answers the question. Follow a discrepancy across the next boundary before attributing it to the player.
