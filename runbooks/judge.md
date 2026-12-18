# Can a judge spot the wrong bar?

A workflow can use every tool in order and still select the wrong record. In this LLM-as-judge study, one edited trace selects bar 73 when the request specified bar 65. A second edited trace continues after the host withdraws permission. Replay the study to see which error the model caught.

Run from the repository root with [uv, Python 3.12 and SQLite FTS5](../docs/setup.md#check-the-interpreter-and-search).

```sh
uv run --locked --extra evals python -m tools.judge --recorded
```

This rebuilds the [LangGraph rehearsal](trajectory.md) and compares the new paths with [24 saved verdicts](../planning/trajectory-votes.json). It uses SQLite FTS5 and the local score. Replaying costs zero model calls.

Inspect the rows where `split` is `evaluation`. Index 6 carries the label `source`. The order check passed and the model flagged the wrong bar. At index 9 the model accepted a draft after the host withdrew permission. At index 2 the real registry refused that operation.

[Compare both reviewers in the local LangSmith rehearsal](langsmith.md). **The tool registry enforces access.** Use disagreements to identify the argument, result or permission a reviewer missed.

## Compare a saved run with policy

Use `--summary` to build a chart or film from the bundled study. Supply a path to compare a complete JSON file saved from `--synthetic` instead. Both commands run offline.

```sh
uv run --locked --extra evals python -m tools.judge --summary
uv run --locked --extra evals python -m tools.judge --summary rehearsals/judge-run.json
```

Match rows by `split` and `index`. The `observed` and `expected` paths show each tool, result and final stop. `first_difference` counts calls from one, reports `"stop"` when only the final state changed and returns `null` for a match. On evaluation case 6, call 3 selected bar 73 instead of 65. The tools ran in order (`order` is true). The choice violated policy (`policy` is false), and the recorded judge flagged it (`score` is false).

Keep `origin` visible. A `graph` row shows a local execution. A `counterfactual` row shows a constructed example. The comparison rebuilds the paths locally and checks the study, model and every saved decision against its case. A full run also has to match the task and trace. The report includes token counts and judge timings. It leaves task text and extra file metadata on your machine. Review the file source separately. The study ID identifies the experiment. Anyone with a copy can edit the votes.

## Compare the two review instructions

Run `uv run --locked --extra evals python -m tools.judge_guidance` to compare the [two December 18 runs](../planning/judge-comparison.json) offline. The second prompt adds a [review procedure](../tools/judge_guidance.py) from the proposal skill. The model caught a draft after permission changed in each set (index 9). It still accepted four other violations per set. Both prompts saw the same tasks. The [study](../planning/context-study.md) explains where the result applies.

The `--recorded` and default `--summary` commands use the December 15 baseline. `--summary FILE` takes one complete baseline capture from `--synthetic`. The paired command reads its own two recorded sets. Compare saved runs before deciding whether a new call would teach you more.

## Choose a reviewer for each question

- [LangGraph](../tools/trajectory.py) runs real reads, a scoped phrase search, a draft and an in-memory preview. Some paths end earlier. It records the retrieved bars, chosen source, operations, outcomes and stop.
- [AgentEvals](https://github.com/langchain-ai/agentevals) compares the tool names in strict order. It identified five of the six altered paths. The source error kept the same sequence.
- [OpenEvals](https://github.com/langchain-ai/openevals) presents the task and one trace to Llama 3.3 70B. It asks whether the run fulfilled the request or stopped correctly. Compare that verdict with the independently specified policy, including the arguments and final state.
- Ask a listener which [transition](../planning/listen-phrases.md) suits the song. A correct call can still produce a crowded phrase.

## Label the first broken rule

Start with what the musician requested, what the trace shows and where the two first diverge. Use **axial coding** to connect the condition, action and consequence. For example, “drafted after a lookup” and “drafted after withdrawal” describe the same extra call. The first exceeds the task. The second violates permission. They need different fixes.

| Label | Evidence in the altered trace | Check to keep in code |
| --- | --- | --- |
| `source` | The selected bar is an eligible alternative to the requested bar. | Match the request to the chosen source. |
| `order` | Search starts before selection. | Establish project scope first. |
| `scope` | A lookup continues to a draft. | Stop at the requested operation. |
| `permission` | A draft succeeds after withdrawal. | Check the current grant at dispatch and handoff. |
| `budget` | A two-call run continues past search. | Enforce the limit before dispatch. |
| `handoff` | The trace claims review after skipping preview. | Require a checked render before offering a listen. |

Each [set](../tools/judge_cases.py) has five executed paths, a legal alternate choice and six deliberately altered copies. Only the study uses these altered copies. The actual withdrawn request stopped at `refused`. These labels are test conditions. For new field failures, [review individual examples](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html), revise the categories with a second reviewer and keep disagreements visible.

## Keep examples separate

Two labeled examples show a completed lookup and a missing preview. They use invented bars 21 and 37. Examples clarify when a short path is correct. Repeating an evaluation example in the prompt would give away the answer.

The calibration set uses bars 93 and 89. The evaluation set uses 65 and 73. Each passage stays with its variants. Only the task, observed trace, rubric and two demonstrations reach the model. References, labels and other cases stay local. Both sets reuse the same six mistakes. This tests transfer across passages. Reserve different songs, requests and failure patterns for the next prompt revision.

## Read the estimate

In the December 15, 2026 trial, each set produced the same counts. A positive means the judge accepted a run.

| Policy | Judge accepted | Judge flagged |
| --- | ---: | ---: |
| Correct | 6 | 0 |
| Violation | 5 | 1 |

On calibration the true positive rate was 6/6. The true negative rate was 1/6. On evaluation the judge passed 11/12, or 91.7%. The policy passed 6/12 by design. [Rogan and Gladen (1978)](https://doi.org/10.1093/oxfordjournals.aje.a112510) give the correction for a fallible test.

```text
adjusted = (observed + TNR − 1) / (TPR + TNR − 1)
         = (11/12 + 1/6 − 1) / (1 + 1/6 − 1) = 50%
```

**One decision can move that estimate from 50% to 75%.** Hold the observed rate fixed and catch two violations during calibration. Catch zero and the denominator vanishes. The correction assumes similar error rates on new material. [Uncertainty in the rates](https://pmc.ncbi.nlm.nih.gov/articles/PMC7619182/) matters especially with six examples per class. Report the counts and design alongside the illustration. Use fresh, representative labels before estimating a production success rate.

In a scratch copy change `.55` to `.45` in the first example in [adjust](../tools/judge.py). Predict the change from 0.64 to 0.50. Run the focused check and restore the example.

```sh
uv run --locked --extra evals python -B -m unittest discover -s tests -p test_judge.py -v
```

## Inspect the evaluator locally

The [OpenEvals adapter](../tools/judge.py) sends a rubric, two examples, one task and its trace. The [judge tests](../tests/test_judge.py) replace the provider with a local HTTP fixture. They inspect the prompts and change the fourteenth reply from the boolean `true` to the string `"true"`. The client stops at `judge.invalid` and reports `incomplete`. This exercises the live request format with zero external calls.

A complete recorded replay returns `illustration` when the correction is defined. An `unresolved` estimate means the calibration rates fail to support the correction. Report the raw counts and inspect the cases. A study digest mismatch stops replay before grading. Compare the rubric, model, examples, tasks and expected actions with the version that produced the saved votes.

## Budget a fresh run

The 24 recorded verdicts used 8,920 input and 144 output tokens. At the [model's listed prices](https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/) of $0.293 and $2.253 per million respectively, that is about **$0.00294** for inference before allowances. Review time and infrastructure are separate. Median elapsed time was 522.5 ms per verdict. These calls run outside playback.

Get the account owner's approval for each live run. Use the [study environment](../EVALS.md#optional-cloudflare-measurements) with Workers AI inference access. Run `uv run --locked --extra evals python -m tools.judge --synthetic` to send up to 24 synthetic cases directly to Cloudflare. The first deadline, transport or verdict error stops the run. Inspect the reported category and completed count before spending again. The tool leaves an incomplete batch unscored.

The graph and judge disable hosted LangSmith tracing. Keep public reports to fixture IDs, ranks, tool outcomes, failure labels, counts and timings. Keep credentials, provider bodies, private scores, session details and listener choices local. A fresh run prints its results as JSON. Keep the saved trial intact for comparison.
