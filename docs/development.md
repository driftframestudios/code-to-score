# Develop Code to Score

Start with the [local checkout setup](setup.md#start-with-recorded-examples). The live server rebuilds the studio on launch. Individual render commands write files and exit. After changing Python, CSS or JavaScript, rerun the relevant command and reload its output. Use a new filename to preserve a comparison.

Open **Developer docs** (**Docs** on a phone) to trace an AI request, find a term or follow a score into playback. The source is [the Developer template](../score/web/developer.html). Use the [interactive blueprint](https://infratone.org/planning/ai-systems-service-blueprint?example=window-seat) to trace a request and the [interactive song-file guide](https://infratone.org/planning/song-guide) to check fields. [Build the portable players](delivery.md) to use both guides in a local archive.

## Follow a note through the code

| Change | Start here | Verify |
| --- | --- | --- |
| A list operation or lesson cue | [Original lesson](../score/reference/lesson.py) → [transcript](../score/rehearsal.py) → [player](../score/web/lesson.js) | Compare the last offbeat and the next downbeat in the [cue table](../score/reference/README.md#compare-the-film-and-the-player). |
| A section or a shared beat | [Song and conditions](../score/window_seat.py) → [band](../score/band.py) → [arrangement](../score/arrangement.py) | Listen to the two voices separately and together. Keep the chord change and drums in time. |
| A live AI drop | [Chord evidence](../score/drop_context.py) → [model fields](../score/directions.py) → [pitch fitting](../score/web/song-harmony.js) → [opening](../score/web/song-drop.js) → [later bars](../score/web/turn-score.js) → [arpeggio ending](../score/web/loop-wheel.js) | Hold the effect and seed fixed. Change just the four notes and [compare the next downbeat](../EVALS.md#check-a-composed-drop). |
| A control or the playhead | [Studio](../score/web/studio.js) → [transport](../score/web/transport.js) | Move a ring, cross a bar boundary and undo. The next pair should keep its own rhythm. |
| An output format | [Command](../score/__main__.py) → [file writer](../score/export.py) | Open the new file and repeat after interrupting a replacement. |
| A producer waiting for space | [Queue decisions](../score/queue_study.py) → [sound](../score/queue_music.py) → [player](../score/web/queue.js) | Compare Cancel and Drop newest. Inspect the reason for the same silence. |
| A song built from phrases | [Motifs](../score/motifs.py) → [score compiler](../score/compose.py) → [mixer](../score/accompaniment.py) | Move one echo and compare the ordered trace and stereo render. |
| An accepted Window Seat rhythm | [Session commands](../score/session.py) → [SQLite transactions](../score/session_store.py) | Retry a keep after reopening. Check that you get the original revision. |
| A queued edit | [Sample boundaries](../score/clock.py) → [browser transport](../score/web/transport.js) | [Pause Seven mid-bar](transport.md) with an edit queued. Resume should finish that same bar before the edit enters. |
| A missing example | [Library](../score/library.py) → [ranking](../score/search.py) → [request](../score/context.py) | Withdraw a source. Inspect the next request and its remaining references. |
| A melody in a different key | [Chunk boundaries](../score/chunks.py) → [motif search](../score/search.py) | Compare [both occurrences](../planning/chunking.md) across the cut and check that revoking a source removes its match. |
| A tool choice | [LangGraph rehearsal](../tools/trajectory.py) → [reference cases](../tools/judge_cases.py) → [judge](../tools/judge.py) | [Replay the verdicts](../runbooks/judge.md). Check the source bar even when all four operations ran in order. |
| An evaluation | [Local LangSmith comparison](../tools/langsmith_rehearsal.py) → [reviewer disagreements](../runbooks/langsmith.md) | Compare the actual refusal in case 2 with the altered trace in case 9. The model accepted both. |
| A stopped request | [Tool permissions](../score/tools.md) → [coordinator](../score/orchestrator.py) → [note trace](../score/trace.md) | Cancel while the writer is busy. Check session status and the files that reached the listener. |
| A saved suggestion | [Selected context](../score/context.py) → [gateway](../score/gateway.py) → [review queue](../score/orchestrator.py) | [Check the pinned model](../score/gateway.md) and replay a [cancelled request](../tests/test_gateway.py). |
| A browser suggestion | [Retriever and receiver](../answer.py) → [instrument](../score/web/studio.js) | Compare a fixed proposal with the original. Replay the wrong-source case in the [receiver tests](../tests/test_reply.py). |

Python supplies both the displayed condition and the outcomes for each combination of guitar and pluck membership. JavaScript reads those outcomes and schedules samples on the browser audio clock. The tuple fields accept slot numbers as data. The Python renderer produces a reference mix for comparison.

### Examine an AI decision in the blueprint

In **Window Seat → Retrieval**, choose the **Runtime** cell. Read how the phrase index ranks eligible records, then follow **How to check it** to see how revoking access changes the next lookup.

![Window Seat retrieval decision showing the runtime, phrase index and suggested access check](blueprint-retrieval.png)

[Read the blueprint source](../planning/ai-systems-service-blueprint.html).

## Choose Node for the developer tools

The local Python player runs on its own. For browser checks, studies and hosting, use the latest Node 22.x patch. CI reads the same major version from [`.nvmrc`](../.nvmrc). With nvm on macOS or Linux, run these commands from the checkout.

```sh
nvm install 22
nvm use
node --version
```

Check the version **in the shell that runs the job**, before starting npm, Wrangler or a test. A scheduled job can pick up a different Node installation. If it uses nvm, run `. "$HOME/.nvm/nvm.sh" && nvm use 22` first.

[The Node security advisory](https://nodejs.org/en/blog/vulnerability/december-2026-json-parse-vulnerability) covers memory corruption in JSON parsing. Node 22 and 24 are unaffected. For Node 26, upgrade to 26.15.1 or later and restart running processes. The server and study tools reject earlier 26.x releases and prerelease builds. Node can load package metadata and static JSON imports before application checks run.

## Run tools or inference in a Linux worker

Keep the studio on the host and choose which operation to isolate. The [worker runbook](../runbooks/isolation.md#setup) covers Linux Docker Engine, macOS with Docker Desktop or Colima, and Windows with Docker Desktop and WSL 2. Start with a policy check on the selected engine, then compare a synthetic result. For the hosted site, follow the [delivery guide](delivery.md). The hosting package serves the players and uses its own inference route.

## Check a change

For a tool or policy change, run the permission check and compare the original verdicts with the reference cases. The commands use synthetic inputs. After the first setup, add `--offline` after `uv run` to use cached packages.

```sh
uv run --locked --extra evals python -m tools.trajectory denied
uv run --locked --extra evals python -m tools.judge --recorded
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

Expect `refused` after search. In the JSON, select the `evaluation` split and compare the requested record with the one used in case 6. The rehearsal compares the tool-order check and saved judge verdicts with policy. If the study digest changes, compare the inputs, examples and rules with the saved study before interpreting the results.

Run the base suite for a change to the score.

```sh
uv run --locked python -m unittest discover -s tests
```

The base environment runs the score checks. To include local inference, MCP and the evaluation tools, run the same Python suite as source review. The tests use synthetic inputs and recorded answers.

```sh
uv run --locked --extra local --extra mcp --extra evals python -B -m unittest discover -s tests
```

[Compare the graph and judge](../EVALS.md#trace-a-tool-decision) with SQLite FTS5 enabled. For browser code, [type-check the JavaScript](../score/README.md#review-a-change) and try the changed interaction on a narrow screen and a wide one.

## Call the studio from an event loop

Use the [notebook example](../planning/local-reply.md#use-a-notebook-or-async-service) for a rhythm suggestion. To build a listening page in memory, use `await listening.adesk()`. For the Worker’s musical choices, use `await cloud_music.acatalog()`. Import both modules with `from score import listening, cloud_music`. Synchronous builds use `listening.desk()` and `cloud_music.catalog()`.

## Local playback and recovery

- **First run** — Run from the folder containing [pyproject.toml](../pyproject.toml) and [uv.lock](../uv.lock). If your environment manages Python separately, install Python 3.12 and run the [startup command with the local extra](setup.md#start-with-recorded-examples). Add `--offline` after `uv run` when the packages are cached. [Fix local startup](setup.md#fix-local-startup).
- **Page opens as text** — Open the generated HTML under `rehearsals/` directly in your browser. Files in [score/web](../score/web) are templates that need the generated score and player.
- **Sound stops** — Return to the player tab, check the output device and press **Resume** or **Play**. To inspect timing silently, run `uv run --locked python -m score --trace`.
- **Model unavailable** — [Try the fixed reply](../planning/local-reply.md#hear-the-example-first) while you [check the runner and model](local-models.md#resolve-a-model-setup-problem).
- **Export interrupted** — Check the destination and available space. The writer stages a complete file beside its destination before replacement. Repeat with a new filename to compare takes.

When you add a playable area, update the [area table](../README.md#find-your-way-around), put its detailed instructions beside the implementation and verify the command in a fresh checkout.

[Project overview](../README.md) · [Agent rehearsal](../AGENTS.md) · [Contribution steps](../CONTRIBUTING.md)

## Check the first edit and return to playback

Run this check when changing the template, player startup or audio lifecycle. Use Node.js 22 and the usual Python setup from the repository root. The player exports replace their previous copies under `rehearsals/`.

```sh
uv run --locked python -m tools.first_edit
npm install --prefix rehearsals --ignore-scripts --no-audit --no-fund playwright@1.62.1
node rehearsals/node_modules/playwright/cli.js install --no-shell chromium webkit
node tools/first-edit.cjs
```

The [browser check](../tools/first-edit.cjs) holds the samples midway through delivery. Tab should skip the controls. The first rack action opens the delay panel. The first Visitor edit should transpose the answer. A short drag on the motif cube should turn it once. The next tap should select the named choice. Play, leave and return. A restored page keeps Visitor selected and waits for you to resume. A new document opens the written score. In Free Play the browser checks that a successful soundcheck changes the next arrangement request. It uses fixed responses and leaves your installed models alone.

The browser chooses whether to retain a page. The check reports a real restoration only after `pageshow.persisted`. On a fresh load it also replays the retained-page events to exercise pause and resume. That replay covers the handlers. It leaves cache eligibility to the browser. See [how the back/forward cache works](https://web.dev/articles/bfcache).

When adding a player, build it through [the exporter](../score/export.py). Keep the data ahead of the module, register helper code before the player and finish binding controls and drawing the score before the module returns. Add another browser case when a new lifecycle can lose a different edit or play a stale note.

## Check the Blueprint and Afterglow

Use Node.js 22 and the Playwright installation above. Build Afterglow and run the [reading layout check](../tools/reading-layout.cjs) from the repository root.

```sh
uv run --locked python -m score.afterglow
node rehearsals/node_modules/playwright/cli.js install --no-shell chromium firefox webkit
node tools/reading-layout.cjs
```

Firefox, Chromium and WebKit check that each decision fits its row, the arrow keys reveal the next decision and clicking below a short description selects the cell. On narrow screens, the tempo should sit clear of the Afterglow title.

## Match the check to the edit

When two tests run the same code, change one result in a scratch copy. Identify which test reports the difference. Keep separate checks for the decision and the output when each catches a different error. For a retry that writes the same WAV, save the first result before starting the next request. For independent cases, use a fresh path for each output.

The source workflow scans history on each run and checks pull request whitespace. It skips the Python environment for a verified documentation-only difference. An unavailable base or a manual run gets the full Python check. The browser workflow builds the three instruments above when their source, shared dependencies or the rehearsal change. Update its paths when introducing a new dependency. For compact delivery, use the [release check](delivery.md#check-a-release) against the actual ZIPs.
