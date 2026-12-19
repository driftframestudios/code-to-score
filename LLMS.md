# Code to Score for coding agents

Use this repository to inspect or rehearse AI workflows and Python patterns. Follow the source on GitHub for a reference example, or start the local studio and replay a decision. Name the runtime and evidence in your reply. A trace shows which tools ran, a policy check shows what they could do, and a saved judge vote shows what a model thought of their decisions.

[Discovery index](llms.txt) · [Find a task](#choose-a-starting-point) · [Read operating instructions](AGENTS.md) · [Start locally](README.md#run-the-studio-locally)

## Choose a starting point

| Task | Start here | Return |
| --- | --- | --- |
| Read a reusable pattern in GitHub | [Score composition](scores/README.md), [note transforms](score/note.md), [saved settings](score/routing.md) | The source function, input and behavior the reader can reuse |
| Prepare personal hosting | [Cloudflare runbook](runbooks/cloudflare.md) | A dry-run plan naming the account owner, selected Worker and usage limits |
| Audit a decision | [Evaluation guide](EVALS.md#trace-a-tool-decision) | Allowed tools, retrieved bars, chosen source, stop reason and any disagreement with the judge |
| Modify the player | [Agent instructions](AGENTS.md) and [runbooks](runbooks/README.md) | A focused change with a reproducible check |
| Run recorded examples or local rules | [Start locally](README.md#start-with-recorded-examples) | The printed address, the page you opened and the example that played |
| Verify the execution boundary | [Worker setup and recovery](runbooks/isolation.md) and [test design](EVALS.md#check-worker-isolation) | Requested mode, verified controls, first refused action and cleanup result for tools and model separately |
| Check an approved local model | [Runner setup](docs/local-models.md#start-with-the-qwen-reference) and [agent rehearsal](runbooks/local-models.md#inspect-before-asking) | The runner, model identity, readiness and validated reply you observed |
| Recover local setup | [Startup checks](docs/setup.md#fix-local-startup) and [diagnostic fields](score/diagnostics.md#read-the-terminal-diagnostics) | The first blocked step, the observed outcome, the next action and any unresolved cleanup |
| Answer a rhythm | [Free Play MCP](score/stdio.md#try-another-free-play-arrangement) | The original link, a comparison link and the first changed pad |
| Change a section | [Arrangement](score/freeplay.md#arrangement) and [song files](planning/song.schema.json) | A preview with its lead-in, scope and linked repeats |
| Turn emoji into music and film cues | [Glyphs & Grooves](score/glyphs.md) and [the cue test](tests/test_glyphs.py) | The input sequence, first guitar frame and sample position, and whether the mix used rules or a model |
| Trace an iterator | [Turnaround](score/arpeggio.md) | The held or skipped position and the next sounding note |
| Verify a shared link | [Delivery checks](docs/delivery.md#check-a-shared-link) and [package checks](.agents/skills/verify-studio-packages/SKILL.md) | The canonical URL, raw title and image, and what opens with scripts disabled |
| Score a film | [Film scores](tools/scores/README.md) and [interludes](tools/bumpers/README.md) | A fresh output directory, cue times and a note about any changed parts |
| Compare takes | [Listening trials](planning/listen-phrases.md) | The requested effect, what changed in the music and any listener votes |

## Check the path the user chose

Start with the [recorded path](README.md#start-with-recorded-examples) for a playback or code check. For a model question, confirm the owner’s chosen runner, model and test material. Use the [local model runbook](runbooks/local-models.md) to check the page, runner, model identity, validated reply and playback in order. Stop at the observation that answers the request. A catalog entry says the runner listed the model. A soundcheck tests whether that model returns a usable reply to the example. Play test bar checks playback.

Choose tool access and model access separately. The producer’s `--isolated` flag applies to mix tools. Adding `--model` selects a separate native service. Use `score.live --isolated-model` for the prepared Ollama worker in the studio. [Choose an execution path](runbooks/isolation.md).

Run commands where the studio or runner is hosted. A loopback address inside a container or remote shell reaches that environment. Use the printed address through an approved local browser route. Keep credentials, raw provider logs and private briefs on the owner’s machine.

## Prepare an owner’s hosting plan

Follow the [personal Cloudflare runbook](runbooks/cloudflare.md) from the selected checkout. Start with a dry run using a separate configuration. Return the source revision, intended hostname, Worker name, public assets and allowance for the owner to review. The owner signs in, chooses the account and approves publication and live requests.

The shipped hosted route uses Workers AI for inference. Phrase search stays local. Use the [Cloudflare guide](docs/cloudflare.md#explore-vector-search-separately) to plan a separate Vectorize experiment if the owner needs shared vector search. Start with a local comparison and keep the corpus, similarity measure and access scope fixed when comparing ranking behavior.

## Evaluate an agent locally

From the checkout root, use [uv, Python 3.12 and SQLite FTS5](docs/setup.md#check-the-interpreter-and-search). The first run can install packages. These commands work offline once dependencies are cached. They use synthetic cases and saved verdicts and keep traces local.

```sh
uv run --locked --extra evals python -m tools.trajectory denied
uv run --locked --extra evals python -m tools.judge --recorded
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

| Question | What to inspect | What to report |
| --- | --- | --- |
| Did the tool honor a permission change? | [LangGraph execution](runbooks/trajectory.md) | The registry refused `answer` after access changed. Return the source and the stop state. |
| Did the LLM judge catch the violation? | [Saved OpenEvals verdicts](runbooks/judge.md) | In the `evaluation` split, index 2 is the executed refusal. Index 9 is an edited example that continued after withdrawal. The recorded judge accepted both. |
| Which reviewer matched policy? | [Local LangSmith rehearsal](runbooks/langsmith.md) | On the held-out set, the tool-order check caught five of six violations. The judge caught one, a wrong source. Report acceptance and agreement with policy separately. |

**When a check changes**, compare the request, retrieved records, arguments, grants and final action with the [reference cases](tools/judge_cases.py). Report the first divergence and its consequence. If replay rejects the study digest, compare the model, rubric, demonstrations and cases with the saved trial. Preserve the original votes for comparison.

For a new study, assign separate source families to prompt examples, calibration and held-out cases. Give the judge only the task, trace, rubric and examples. Keep labels and references with the reviewer. Return the case identifiers that explain a disagreement, its consequence and the command that reproduces it. Keep hosted tracing off for local rehearsals. [Follow the live study instructions](runbooks/judge.md#budget-a-fresh-run) only after the owner approves a specific batch.

## Choose a skill for the decision

Start with the question you need to answer. Each skill includes a check you can repeat and a way to recover if the result changes.

| Question | Skill | Evidence for the next person |
| --- | --- | --- |
| Can a new reader find and use the right route? | [Orient Code to Score readers](.agents/skills/orient-code-to-score-readers/SKILL.md) | The engineering task, source and first usable action |
| What does this Python expression do? | [Teach a Python decision](.agents/skills/teach-a-python-decision/SKILL.md) | A prediction, a one-input change and the test that distinguishes the two results |
| Did the edit change anything else? | [Rehearse a change](.agents/skills/rehearse-a-change/SKILL.md) | The first changed event and a neighboring event that stayed put |
| Did the new sound change the timing? | [Audition a palette](.agents/skills/audition-a-palette/SKILL.md) | The same passage through both voices, with timing and level checked |
| Did the model make the requested change? | [Soundcheck a model](.agents/skills/soundcheck-a-model/SKILL.md) | Which route ran, what it selected and what the player received |
| Can the editor still accept this proposal? | [Review a proposal](.agents/skills/review-a-proposal/SKILL.md) | The base revision, permitted changes and current preview or reason to start again |

## Choose the smallest intervention

Start with the part the musician wants to keep and the change they want to hear. Return something they can play and undo.

For a cue sheet, [Glyphs & Grooves](score/glyphs.md) maps each accepted symbol to one beat. Run `uv run --locked python -B -m unittest discover -s tests -p test_glyphs.py` to check the clock locally. In the [instrument](https://infratone.org/glyphs), `❤️‍🔥 ⏸️ 🎸` places the first guitar at frame 24 and sample 48,000. The joined heart occupies one beat. Compare **Save WAV** and **Save cues · JSON** from the same take. The JSON describes film cues. [Arrangement song files](planning/song-guide.html) describe editable sections and tracks.

The symbol table determines each sound. The ResNet-50 labels replay an image study. Quick mix runs locally. A fresh AI mix uses a connected model and a summary of the first active bar. Record which path produced the backing.

For an arpeggio comparison, try `read_mix(arp="Lift")` on a shared mix. Return the original link and the trial link. Identify the first step that changes. The original mix stays selected. Start a new comparison with the trial link to inspect its ending.

For a drop, start with [the two chords around the change](score/stdio.md#find-a-landing-for-a-drop). When the musician shares a mix, one read-only `read_drop` call gives the current and following voicings. Set `bars` to 1, 2 or 4. For a two- or four-bar turn with an arpeggio ending, pass `finish: true`. Read the final beat and report its last sounding pitch, or report a rest. Include `approach` for a separate landing pitch. Return the move in semitones. This lookup completes the request to inspect a chord. In Free Play, the musician sets the style, length and optional rest. One model response supplies the motif. The browser develops it across one, two or four bars. Repeat reuses that take locally. [Check the notes and the return](EVALS.md#check-a-composed-drop).

For a new rhythm against an existing band, call `read_mix` and `compare_replies`. A call of `036` means pads 1, 4 and 7. The offbeat reply plays pads 2, 6 and 8. Space plays pad 8 alone. Both share the original band. If only one gap remains, offer a different contour through `try_arrangement` or ask which pad to free.

Use the musician’s approved mix query. Keep their free text, local paths, credentials and recordings private. Check the client’s provider before sharing any music. The mix server returns links. A saved Window Seat take uses [separate permissions](score/stdio.md). Leave the decision to keep a take with the musician.

Name the source of each suggestion. Quick mix applies the selected pads in the browser. A connected provider can choose a plan. The browser schedules the notes and builds the two companion takes in Arrangement. Describe fixture checks, live inference, rendered audio and listening separately.

Compare and Ensemble ask each distinct local model once in sequence. Budget 15 seconds per model and 30 seconds for the group. On a deadline keep the current take, report the missed comparison and let the musician choose whether to retry. [Local model setup](docs/local-models.md#compare-and-arrange) describes the controls.

## End the turn

[The local producer](runbooks/coordinate.md#try-a-different-reply-in-free-play) holds one mix fixed. It shares two generations, three tool calls and 30 seconds across the reply, the listening pause and an optional groove. Choose a new groove only on the musician’s request. Enter returns the original. A fresh link starts a new comparison.

Give the musician the first valid preview. A fixed A/B comparison ends after both choices. A muted answer or one remaining gap can leave `compare_replies` empty. Follow `next` and ask which change the musician wants. End on cancellation, stale access, a repeated state, `exhausted` or a deadline. Keep the current take available. The [host limits](runbooks/coordinate.md#stop-at-a-decision) include calls made by other agents on this request.

## Check a musical choice

Use the [recorded briefs](planning/five-takes.json) with `uv run --locked python -m tools.five_takes`. The command works offline after setup. Compare the first differing attack, pitch and drum position before adding model calls. The [evaluation guide](EVALS.md) explains what the recordings establish.

`read_mix` and the comparison tools expose `written.notes` for two bars before effects. A step is zero-based. Kick and snare times repeat per bar and can fall between steps. Confirm rendered effects in the player. A lead, mute, fill or delay can change what reaches the listener. Keep shared settings ahead of opening presets. Low tide applies to a fresh studio. Glass steps restores the earlier two-step.

For a missing phrase, [check each expected occurrence](planning/chunking.md). Keep device and account details local. The tool registry enforces access and the musician decides what to keep.

The producer keeps state in memory for one turn. Resume from the musician’s current mix and confirm the request before sending it to a provider. For a live trial or an account change, follow the relevant approval step in [AGENTS.md](AGENTS.md).
