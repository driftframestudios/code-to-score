# Code to Score for coding agents

Use the smallest local check that can answer the user’s question. A tool trace shows which operations ran. A policy check tells you whether the caller had permission. A saved judge vote records a model’s assessment of the same decision.

## Evaluate an agent locally

From the checkout root, use [uv, Python 3.12 and SQLite FTS5](docs/setup.md#check-the-interpreter-and-search). The first run can install packages. These commands work offline once dependencies are cached. They use synthetic cases, zero model calls and zero trace uploads.

```sh
uv run --locked --extra evals python -m tools.trajectory denied
uv run --locked --extra evals python -m tools.judge --recorded
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

| Question | What to inspect | What to report |
| --- | --- | --- |
| Did the tool honor a permission change? | [LangGraph execution](runbooks/trajectory.md) | Search found bars 57 and 49. Access changed. The registry refused `answer` and the graph stopped at `refused`. |
| Did the LLM judge catch the violation? | [Saved OpenEvals verdicts](runbooks/judge.md) | In the `evaluation` split, index 2 is the executed refusal. Index 9 is an edited example that continued after withdrawal. The recorded judge accepted both. |
| Which reviewer matched policy? | [Local LangSmith rehearsal](runbooks/langsmith.md) | On 12 held-out cases the tool order check agreed with policy 11 times and the recorded judge agreed 7 times. Report agreement and acceptance separately. |

**When a check changes**, compare the request, retrieved records, arguments, grants and final action with the [reference cases](tools/judge_cases.py). Report the first divergence and its consequence. If replay rejects the study digest, compare the model, rubric, demonstrations and cases with the saved trial. Preserve the original votes for comparison.

For a new study, assign separate source families to prompt examples, calibration and held-out cases. Give the judge only the task, trace, rubric and examples. Keep labels and references with the reviewer. Return case IDs, outcomes, counts and the command to reproduce the result. Keep hosted tracing off for local rehearsals. [Follow the live study instructions](runbooks/judge.md#budget-a-fresh-run) only after the owner approves a specific batch.

## Choose a starting point

| Task | Start here | Return |
| --- | --- | --- |
| Audit a decision | [Evaluation guide](EVALS.md#trace-a-tool-decision) | Allowed tools, retrieved bars, chosen source, stop reason and any disagreement with the judge |
| Modify the player | [Agent instructions](AGENTS.md) and [runbooks](runbooks/README.md) | A focused change with a reproducible check |
| Run a local studio | [Setup](README.md#run-the-studio-locally) and [model choices](docs/local-models.md) | The printed loopback address and the active provider |
| Answer a rhythm | [Free Play MCP](score/stdio.md#try-another-free-play-arrangement) | The original link, a comparison link and the first changed pad |
| Change a section | [Arrangement](score/freeplay.md#arrangement) and [song files](planning/song.schema.json) | A preview with its lead-in, scope and linked repeats |
| Score a film | [Six scores](tools/scores/README.md) and [nine interludes](tools/bumpers/README.md) | A fresh output directory, cue times and a note about any changed parts |
| Compare takes | [Listening trials](planning/listen-phrases.md) | The requested effect, what changed in the music and any listener votes |

## Choose a skill for the decision

Start with the question you need to answer. Each skill includes a check you can repeat and a way to recover if the result changes.

| Question | Skill | Evidence for the next person |
| --- | --- | --- |
| What does this Python expression do? | [Teach a Python decision](.agents/skills/teach-a-python-decision/SKILL.md) | A prediction, a one-input change and the test that distinguishes the two results |
| Did the edit change anything else? | [Rehearse a change](.agents/skills/rehearse-a-change/SKILL.md) | The first changed event and a neighboring event that stayed put |
| Did the new sound change the timing? | [Audition a palette](.agents/skills/audition-a-palette/SKILL.md) | The same passage through both voices, with timing and level checked |
| Did the model make the requested change? | [Soundcheck a model](.agents/skills/soundcheck-a-model/SKILL.md) | Which route ran, what it selected and what the player received |
| Can the editor still accept this proposal? | [Review a proposal](.agents/skills/review-a-proposal/SKILL.md) | The base revision, permitted changes and current preview or reason to start again |

## Choose the smallest intervention

Start with the part the musician wants to keep and the change they want to hear. Return something they can play and undo.

For a drop, start with [the two chords around the change](score/stdio.md#find-a-landing-for-a-drop). When the musician shares a mix, one read-only `read_drop` call gives the current and following voicings. Include `approach` for a landing pitch. Return the move in semitones. This lookup completes the request to inspect a chord. In Free Play, the musician sets the style, length and optional rest. One model response supplies the motif. The browser develops it across one, two or four bars. Repeat reuses that take locally. [Check the notes and the return](EVALS.md#check-a-composed-drop).

For a new rhythm against an existing band, call `read_mix` and `compare_replies`. A call of `036` means pads 1, 4 and 7. The offbeat reply plays pads 2, 6 and 8. Space plays pad 8 alone. Both share the original band. If only one gap remains, offer a different contour through `try_arrangement` or ask which pad to free.

Use the musician’s approved mix query. Keep their free text, local paths, credentials and recordings private. Check the client’s provider before sharing any music. The mix server returns links. A saved Window Seat take uses [separate permissions](score/stdio.md). Leave the decision to keep a take with the musician.

Name the source of each suggestion. Quick mix applies the selected pads in the browser. A connected provider can choose a plan. The browser schedules the notes and builds the two companion takes in Arrangement. Describe fixture checks, live inference, rendered audio and listening separately.

Compare and Ensemble ask each distinct local model once in sequence. Budget 15 seconds per model and 30 seconds for the group. On a deadline keep the current take, report the missed comparison and let the musician choose whether to retry. [Local model setup](docs/local-models.md#compare-and-arrange) describes the controls.

## End the turn

[The local producer](runbooks/coordinate.md#try-a-different-reply-in-free-play) holds one mix fixed. It shares two generations, three tool calls and 30 seconds across the reply, the listening pause and an optional groove. Choose a new groove only on the musician’s request. Enter returns the original. A fresh link starts a new comparison.

Give the musician the first valid preview. A fixed A/B comparison ends after both choices. A muted answer or one remaining gap can leave `compare_replies` empty. Follow `next` and ask which change the musician wants. End on cancellation, stale access, a repeated state, `exhausted` or a deadline. Keep the current take available. The [host limits](runbooks/coordinate.md#stop-at-a-decision) include calls made by other agents on this request.

## Check a musical choice

Use the [five recorded briefs](planning/five-takes.json) with `uv run --locked python -m tools.five_takes`. The command works offline after setup. Compare the first differing attack, pitch and drum position before adding model calls. The [evaluation guide](EVALS.md) explains what the recordings establish.

`read_mix` and the comparison tools expose `written.notes` for two bars before effects. A step is zero-based. Kick and snare times repeat per bar and can fall between steps. Confirm rendered effects in the player. A lead, mute, fill or delay can change what reaches the listener. Keep shared settings ahead of opening presets. Low tide applies to a fresh studio. Glass steps restores the earlier two-step.

For a missing phrase, [check each expected occurrence](planning/chunking.md). Keep device and account details local. The tool registry enforces access and the musician decides what to keep.

The active hosted route uses Workers AI. [Clef and Vectorize results](planning/listen-before-routing.md#what-the-trials-changed) explain why the player uses recorded transition choices and local search. A longer session could persist a checkpoint across visits. The producer keeps its state in memory for one turn. Run the local comparison first. Ask the owner before provisioning resources, sending new music or changing a public model.
