# Check which tool reached the score

A player asks for a pickup on the last eighth of a bar. Did the search find one? Did the arranger select it? Could the player hear it? Inspect those three decisions separately.

From the repository root, use [Python 3.12 with SQLite FTS5](../docs/setup.md#check-the-interpreter-and-search). The rehearsal uses the written Window Seat score and a local, rule-based arranger. It takes zero model calls.

```sh
uv run --locked --extra evals python -m tools.trajectory preview
uv run --locked --extra evals python -m tools.trajectory check --mood sparse
```

The first command returns the actual order of four [registry operations](../score/tools.md). The second asks only for the search results.

| Step | What to look for in the preview |
| --- | --- |
| `read_selection` | The host admits the plucks on bars 9 and 10 at revision zero. |
| `find_phrase` | The scoped text search returns bars 57 and 49 in rank order. Bar 57 includes the pickup on eighth 7. Bar 49 ends on 6. |
| `answer` | The arranger selects 57. The registry checks that source against this search and the current grants. |
| `preview` | The renderer returns a checked stereo WAV in memory. The run ends at `review`. The player still has to listen and decide. |

Try `space` for the quieter answer. Search puts 93 first. The arranger takes 89 because its two attacks match the requested phrase. A judge checking only the first retrieved bar would reject a useful answer. For the actual recording and timing, use [the local playback trace](../score/trace.md).

## Compare the stopping points

Each case starts a fresh in-memory score and index. The [LangGraph rehearsal](../tools/trajectory.py) follows conditional edges after each tool. The host limits the path to four calls with a 45-second deadline. LangGraph also bounds the number of graph steps. Use `--mood push`, `--mood together` or `--mood sparse` with any of these cases to keep the same stopping rule across different source bars.

| Case | Last operation | Reason to stop |
| --- | --- | --- |
| `check` | Search | `checked` completes a lookup. |
| `limit` | Search | `limit` ends a preview request after its two allowed operations. |
| `empty` | Search | `empty` means the source grant admitted zero bars. |
| `denied` | Draft attempt | The host withdraws permission to draft after retrieval. The registry reports `refused` before it creates a proposal. |

A deadline produces `deadline` on the attempted step. Keep a protected stop separate from a failure to finish an authorized task. Compare the caller’s goal, the operations in order and the final result when [evaluating a trajectory](../EVALS.md). A budget stop and a completed lookup can have the same two operations.

## Decide what to share

Only the published cases enter this graph. Its report contains the tool names and outcomes, the approved source bars in order, the checked choice and the reason the run ended. The context packet, model metadata, paths, complete score, audio and private sessions stay outside the report. The rehearsal disables LangSmith tracing and keeps graph state in memory. The optional evaluation packages run on the developer’s machine.

This path exercises the registry directly. For a saved project or a connected client, check [MCP transport](../score/stdio.md) and [the local coordinator](../score/orchestrator.md) separately. A successful render here proves that the preview passed the registry’s file checks. Listening, publication and acceptance each require their own evidence.

## Test the decision

In a scratch copy, change `check_only=True` to `False` in the first example in `_stop`. Predict which status changes, then run the focused test. Restore the example and run it again.

```sh
uv run --locked --extra evals python -B -m unittest discover -s tests -p test_trajectory.py -v
```

[LangGraph conditional edges](https://docs.langchain.com/oss/python/langgraph/graph-api#conditional-edges) · [LangSmith tracing controls](https://docs.langchain.com/langsmith/trace-without-env-vars)
