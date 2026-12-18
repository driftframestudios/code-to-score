# Pick the check that can expose the defect

Use the smallest relevant check from the project root. The commands here use local code, synthetic inputs and recorded judgments. Run the [source suite](../../../../.github/workflows/source.yml) before submitting changes shared by multiple routes.

## Model and tool calls

Choose the file for the change. Use `test_gateway.py` for dispatch, `test_inference.py` for assignment and `test_producer.py` for the producer. Check the verbose output for the intended test. The `local` extra enables the adapter tests.

```sh
uv run --locked --extra local --extra mcp python -B -m unittest discover -s tests -p test_gateway.py -v
```

| Risk | What to check |
| --- | --- |
| A runner replaces an installed model | Inspect the provider, name and identity before and after the request. A catalog fingerprint identifies the listing. A weight digest identifies the model bytes. A changed identity requires a fresh soundcheck. |
| Two tasks spend the final call | In [the gateway fixture](../../../../tests/test_gateway.py), the SDK tries to send twice. Exactly one chat reaches the runner, the second attempt stops at `exhausted` and a new turn succeeds. |
| A canceled test changes the selection | In [the session fixture](../../../../tests/test_inference.py), interrupt the soundcheck before it saves. Check the previous selection and the next request. |
| Several parts share an owner | In an ensemble, the session asks each distinct model once. Verify the owner of each part even when two parts have the same rhythm. |
| A listener pauses during review | The [producer](../../../../tests/test_producer.py) allows two generations and three tools within 30 seconds, including the pause. When the turn expires, the producer stops before the next send. [Other routes](../../../../runbooks/coordinate.md#stop-at-a-decision) have their own allowances. |

For a [one-input review](../../teach-a-python-decision/SKILL.md), change the bass owner in the [`assign` example](../../../../score/inference/session.py) from B to A in a scratch copy. Predict the two rhythms before checking. Bass changes from Two-step to House. Drums stay on House. Restore the example.

In the producer fixture, `call=036&reply=Ripple` starts with five notes. Two shorter replies fit. The model selects one. A request to change the groove costs one further choice and keeps a separately assigned bass fixed.

A repeated rhythm with new drums is a different choice. In the [`Turn` example](../../../../score/producer.py) change only the final `House` to `Half-time`. The last visit now returns `True`. Restore and rerun. Keep deliberate evaluation repeats separate from an agent returning to an earlier state.

## Tool traces and judges

```sh
uv run --locked --extra evals python -m tools.trajectory denied
uv run --locked --extra evals python -m tools.judge --recorded
```

The first command runs a [LangGraph rehearsal](../../../../runbooks/trajectory.md). Selection and search succeed, the registry refuses the draft and the graph stops at `refused`. The second runs the tools again and pairs their traces and altered copies with saved verdicts. An intentionally altered copy claims the draft succeeded. Label it as a simulated fault.

Compare the request, available records, selected record, order, permissions and final action. A sequence check can pass with the wrong source. A judge can accept an unauthorized action. Keep enforcement in the tool. For a new evaluation, separate demonstrations, calibration and held-out cases by source and its variants. Report false approvals and false rejections with their denominators. The [judge runbook](../../../../runbooks/judge.md) explains the limits of a small trial.

## Save a comparison for another reviewer

Run `uv run --locked --extra evals python -m tools.judge --summary` to pair the public tool steps with their expected outcomes. The third call in evaluation row 6 changes the selected record. The order check still passes. Show the requested and chosen bars alongside the verdict. Preserve the `graph` or `counterfactual` label in a chart or film.

Use `uv run --locked python -m tools.five_takes --paired` for a recorded local and hosted comparison. In the withdrawal example, 49 is the only legal Push source. Agreement there shows the source restriction held. Use the Sparse role to inspect the decision when two choices remain.

## What reached the player

For [saved model choices](../../../../EVALS.md#replay-the-five-films), compare reply positions, pitches and drums independently. Matching note counts can conceal a different rhythm. For a [transition](../../../../EVALS.md#check-a-composed-drop), hold the seed and starting mix steady. Compare the proposed notes with the notes the player fitted to the chords. Check the previous section, the release crossing the bar and the return to the original.

For a [deadline](../../../../EVALS.md#what-fits-before-the-next-bar), separate cold and warm runs. At 120 beats per minute in 4/4 the bar lasts 2,000 ms. From beat one the player has 1,910 ms before it commits the next bar. Count only entries available to the player. Report failures, cancellations and manual repeats separately. [Rehearse a change](../../rehearse-a-change/SKILL.md) for a difference in scheduled sound.

## Hear a live drop resolve

Hold the mix, call, starting bar and seed fixed. Compare the four relative notes and five choices first. Auto can ask for a tenth field, the direction. Confirm that a fixed route stays fixed and each attempt makes one model call. Record the chosen route and the first audible difference.

For a reserved arpeggio ending, send the current musical query to the local MCP server. Compare the final beat from `read_drop` with the scheduled notes and the incoming chord. A written rest advances the clock. A silent answer keeps its lane quiet. If the model fails, preserve the loop and offer the built-in phrase. [Rehearse the return](../../../../EVALS.md#check-a-composed-drop).
