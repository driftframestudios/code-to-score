---
name: teach-a-python-decision
description: Write or review executable Python docstrings when a small edit can reveal ordering, consumption, validation timing or ownership. Choose the next check from the failure a caller could observe.
---

# Teach a Python decision

Start with one prediction a reviewer can challenge. Ask what reaches the caller, at what position, and what stays available if the operation stops. Put the smallest repeatable example beside the function that makes that decision.

## Choose the primitive

| Question | Show in the docstring | Exercise further when the change reaches… |
| --- | --- | --- |
| Which event wins a tie? | Two simultaneous events in opposite orders and the next unaffected hit | The scheduler, a buffer crossing a bar, or the browser clock |
| What reaches a consumer before validation fails? | The delivered prefix and the failure, or the first rejected item | A write, rollback, retry or cancelled task |
| Which version owns a note? | One edited note and the corresponding note on the original | A second editor, a stored take or a reload |
| Which source can appear? | One query or grant change and the resulting position or eligible ID | Revocation during a request or an unavailable provider |

For example, five notes paired with four accents can deliver four pairs before strict streaming raises. Validating both lengths first delivers zero. With an explicit default of 1, the fifth note D gets accent 1. Show those quantities when delivery is the contract. A total alone would hide which note received the accent. When a function returns an iterator, advance it in the example. A generator object alone proves little.

## Write the comparison

Use a verb and the caller’s units. Name the choice that changes the result. Project the actual return value onto a small tuple, position or state. Show a stable neighbor when it rules out a plausible mistake. Use an expected exception only when its type or point of failure teaches the contract. Let the tests exercise other malformed inputs, resource cleanup and recovery. Put judgments about tone in listening notes.

[Phrase search](../../../score/search.py) gives a reviewer this experiment. Change just the first query from `GBDE` to `GBED` in a scratch copy. Predict where the match starts before opening the expected output.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_search.py -v
```

The first example expects `[6]` and reports `[0]`. Both queries still match once. Restore the query and rerun. If both edits pass, check that the test output names the function. Register the module with `doctest.DocTestSuite` in its [test file](../../../tests/test_search.py). Keep a single discovery route.

## Test a refusal the next agent can count

Keep a valid neighbor in the example. In [the reply check](../../../score/inference/replies.py), a step of `1` passes and `true` produces `reply choice` even though Python considers them equal. Change only the boolean to `1`. The expected refusal line should disappear. Run `uv run --locked python -B -m unittest discover -s tests -p test_suggestion.py -v`, then restore and repeat. Assert the code and reason in automation. Review the musician’s recovery message separately. Use a synthetic value when checking what appears in a log.

## Hand off a prediction

Give a second reviewer the starting score, the one input to change and a nearby event to preserve. Ask them to predict the result before reading your observation. For the [Encore figure](../../../runbooks/arrange.md), a change to one chord index can leave the note count and pitch set intact. Compare the fourth and fifth pitches. If the prediction holds in Python and the sound still differs, follow the direct note and its echo into the mix. A passing example establishes the local decision. It takes a playback comparison to check the listener’s result.

## Decide how far to test

1. **Predict and replay.** For a new behavior, write the expected outcome first. For a review, run the original, change one input in a scratch copy, then restore it. Preserve the author’s working files. If the prediction fails, follow that input through the branch, yield or write where the two outcomes diverge. Confirm the intended contract before changing an expectation.
2. **Check the caller.** Use the nearest unit test for a second behavior the example leaves open. For the search edit, confirm that the returned interval still plays the expected first note. Stop adding cases when they would catch the same mistake.
3. **Follow shared effects.** Run the relevant integration or playback check when the change crosses storage, a provider, export or an audio boundary. Run the repository suite for shared behavior and before merging code. This project uses `uv run --locked python -B -m unittest discover -s tests`. CI also installs the optional provider packages. In a pytest project use its configured discovery and suite commands.
4. **Hand over the disagreement.** Give the next person or agent the revision, exact command, one edit, expected result, observed result and restored state. Ask them to make their own prediction before reading yours. Record the remaining listening or device question separately.

Choose the first check that can expose the fault. A lost database write belongs at the transaction boundary. A spelling correction needs a reading pass. The [rehearsal skill](../rehearse-a-change/SKILL.md) covers pitch, timing and playback evidence.
