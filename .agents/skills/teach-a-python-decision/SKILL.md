---
name: teach-a-python-decision
description: Writes and reviews executable Python docstrings that reveal a caller’s first changed result. Applies when one input can expose ordering, consumption, validation timing, shared state or a stopping rule.
---

# Teach a Python decision

## Contract

- **What:** Put one prediction beside the function that makes the decision. Give a reviewer an input they can edit and a command that checks the consequence.
- **When:** Two plausible implementations produce different results for the caller. A one-millisecond change can push a note to the next beat.
- **Boundaries:** Use deterministic inputs in memory. Test live resources, concurrent changes and recovery at the boundary where they occur. Keep the original files intact during a review.
- **Result:** A person or agent can reproduce the original, explain the first difference after a small edit and restore the example. The next check covers a separate risk.

## Choose the primitive

Start at the first consumer. If a search returns one result in either case, the useful question may be *where* it starts. If a function writes as it reads, check how many items reached the destination before the first error.

| Decision | Show in the docstring | Follow in the caller when relevant |
| --- | --- | --- |
| Which event wins a tie? | Two simultaneous hits and their order | Which one the scheduler plays first |
| What survives a failed read? | Advance the iterator. Show the delivered prefix and the first refusal. | Which writes persist after a retry |
| Who owns a change? | The edited value beside its counterpart in the original | What a second editor sees after reloading |
| Which input is valid? | A passing value and the code for a nearly identical invalid value | Whether a rejected proposal reached storage |
| When should an agent stop? | The same last tool result under two requested outcomes | The actual calls, their arguments and any side effects |

## Rules

### Rule: Choose an answer the reader can derive

Use a short example with a known answer. Work it out by hand or from an independent reference. An assertion that calls the same helper on both sides repeats its mistakes. Give positions a starting index, identify the clock for timings and keep a stable neighbor when it distinguishes two explanations.

### Rule: Show where the effect begins

Pairing five notes with four accents illustrates why the exception alone can mislead. Iterating over `zip(notes, accents, strict=True)` can deliver four pairs before Python raises. Building the complete tuple before playback delivers zero pairs on that failure. If the caller supplies a default accent, show the fifth note and its value. Choose the case the function actually implements.

### Rule: Give the example one discovery path

Follow [test_search.py](../../../tests/test_search.py). Its `load_tests` hook adds `doctest.DocTestSuite(phrase_search)` to the existing suite. Run discovery with `-v` and look for the specific function. If it’s missing, check module registration, optional dependencies and skipped tests before interpreting a pass. An existing test that already teaches the decision can carry the example.

## Decide how far to test

1. **Predict.** Name the function, one input to change and a result that should stay fixed. Give a second reviewer the revision, edit and command before sharing your prediction.
2. **Replay.** Run the original in a disposable copy. Change only the input and keep the expectation fixed. Read the first mismatch. Restore the input and rerun the same command. If the baseline fails, settle that discrepancy first.
3. **Check the caller.** Trace an unexpected result to the first branch, slice, yield or write that differs. Clarify the intended behavior before editing the expected output. Add a unit test for a remaining risk, such as preserving the matched source across retrieval.
4. **Check shared effects.** Follow a changed write, request or render into the relevant integration test. Use [Rehearse a change](../rehearse-a-change/SKILL.md) when the question reaches playback. For shared Python behavior or a code submission, run the [repository checks](../../../.github/workflows/source.yml) with the applicable extras. A docstring edit alone usually needs the focused test and a reading pass.

## Try one change

The [`_notes` generator](../../../score/search.py) compares slices of the source with a sequence of notes. It yields each match with its start and exclusive end. Change only the first `GBDE` query in the docstring to `GBED`. Predict the zero-based start, then run this from the project root.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_search.py -v
```

The first example now finds `[0]` where it expected `[6]`. Both searches still find one match. The caller test checks the four pitches, the three-second offset into the preview and access to the source. Restore `GBDE` and confirm that all three checks pass.

### Scenario: A valid number and a JSON boolean compare equal

- Given [`read_choices`](../../../score/inference/replies.py) permits steps 1 and 4, Python considers `True == 1` true.
- When the model supplies JSON `true`, the parser checks both type and value.
- Then the caller receives `reply choice`. Replacing `true` with `1` in the example returns `{'step': 1}` instead of the refusal.

Run the [reply tests](../../../tests/test_suggestion.py) with the same command and `-p test_suggestion.py`. Restore the boolean. Keep the stable failure code in the example and review the user’s recovery message in the interface.

## Completion

Compare the reviewer’s prediction with the observation. Report the command, the one edit, the first difference, the stable result and the restored state. Stop when another example would catch the same mistake. Reopen the check if a new consumer changes the required units, order or point of delivery.
