# Compare two reviewers locally with LangSmith

Use this rehearsal to find mistakes that a tool-order check or an LLM judge can miss. It exercises the registry and evaluates stored model decisions on synthetic tasks. The result is a terminal report. You can run it without a LangSmith account, a Cloudflare key or a local model.

## Reproduce the comparison

Run from the repository root after [setting up uv and Python 3.12 with SQLite FTS5](../docs/setup.md#check-the-interpreter-and-search).

```sh
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

The first run may fetch locked packages. For a disconnected run with the packages cached, add `--offline` after `uv run`. The pinned SDK prints a beta warning about `upload_runs` and generates a local experiment name. Look for these four lines.

```text
Tool order agreed with policy on 11/12.
Disagreements: source
Recorded judge agreed with policy on 7/12.
Disagreements: order, scope, permission, budget, handoff
```

**Agreement means the reviewer reached the policy decision.** At evaluation index 2, the host withdraws permission and the registry refuses the draft. Both reviewers correctly accept the refusal. At index 9, an altered trace proceeds after withdrawal. The judge accepts that trace too.

## Inspect a disagreement

1. Run `uv run --locked --extra evals python -m tools.judge --recorded` for the underlying JSON. Use the pair `split` and `index` to identify a row. Both sets start at zero.
2. In the `evaluation` split, examine index 6. The task asks for source 65. The trace uses source 73 in the expected sequence of calls. AgentEvals accepts the order. The recorded judge catches the wrong argument.
3. Compare the task, arguments, grant and final state with the [policy cases](../tools/judge_cases.py). Report the first divergence and its effect. The registry enforces permission. A reviewer’s vote measures how well it recognized the outcome.

## What runs on this machine

- [LangGraph](../tools/trajectory.py) executes five paths per split with the real local tools. Each split also includes one valid alternate and six deliberately altered traces.
- [The replay](../tools/judge.py) checks the study digest, recomputes strict tool order with AgentEvals and pairs each case with the original OpenEvals verdict. A changed rubric, model, example or task can invalidate the pairing. Keep the original study intact for comparison.
- [The LangSmith runner](../tools/langsmith_rehearsal.py) passes a case index to the target and the policy label to the evaluator. It scores each reviewer separately on the 12 held-out cases. The other 12 cases serve calibration.
- The [SDK evaluation](https://reference.langchain.com/python/langsmith/client/Client/evaluate) uses in-memory examples, `upload_runs=False` and `disable_evaluator_tracing=True`. The runner turns off tracing in its own context. The [offline regression test](../tests/test_judge.py) checks for DNS and connection attempts with tracing enabled in the environment.

## Hand off the result

Return the command, held-out counts, case identifiers, disagreement types and any incomplete run. A change in agreement calls for a review of the affected cases. A small balanced set tells you which failures to investigate. Estimate a production failure rate from representative traffic and independent labels.

For a fresh model study, [plan the request count and obtain approval](judge.md#budget-a-fresh-run). Separate prompt examples, calibration and held-out sources. Keep private inputs, keys and local paths out of reports. This rehearsal needs only the checked-in synthetic cases and votes.
