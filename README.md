# Code to Score

Code to Score is a hands-on testbed for AI systems engineering, LLM operations (LLMOps) and computer science. Run a [multi-agent workflow](score/ensemble.md) locally, inspect the records each worker can use and test whether it stops when permission changes.

Start with deterministic replays or connect a live model. The studio turns the results into a musical arrangement so you can hear what changes when a search misses a record or a worker misses a deadline.

[Run an evaluation](#run-an-evaluation-locally) · [Explore the code](#how-the-system-works) · [Learning map](#find-your-way-around) · [Run locally](#run-the-studio-locally) · [Open the studio](https://infratone.org/) · [Guide a coding agent](LLMS.md)

**What can a judge miss?** In a [recorded LLM-as-judge evaluation](EVALS.md#compare-the-judge-with-the-policy), a model reviewed each request and its sequence of tool calls. It accepted 11 of 12 held-out traces. Only six followed policy. A strict tool-order check caught five of the six violations. The one it missed used the right tools in the right order to select the wrong record.

## Run an evaluation locally

Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first run downloads Python 3.12 and locked dependencies as needed. If you use an existing interpreter, [check SQLite FTS5](docs/setup.md#check-the-interpreter-and-search). These commands use synthetic inputs and saved model decisions. You can run them without a model, account or API key.

```sh
git clone https://github.com/driftframestudios/code-to-score.git
cd code-to-score
uv run --locked --extra evals python -m tools.trajectory denied
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

1. **Check a permission change.** LangGraph runs the [tool registry](score/tools.py). The host withdraws access after retrieval. Look for `refused` before a draft exists. Change `denied` to `preview` to see the same search reach `review`.
2. **Compare two evaluators.** The [local LangSmith rehearsal](runbooks/langsmith.md) compares each decision with the policy label. AgentEvals checks tool order and agrees on 11 of 12 cases. The recorded Llama 3.3 70B judge agrees on 7 of 12. These counts describe a small, deliberately balanced test set.
3. **Inspect the disagreements.** Run `uv run --locked --extra evals python -m tools.judge --recorded`. In the evaluation split, compare the source in case 6 and the permission change in case 9. [See the OpenEvals rubric and examples](tools/judge.py) and [how to evaluate a new judge](runbooks/judge.md).

After setup, add `--offline` after `uv run` to use cached packages. The rehearsal keeps results local. [EVALS.md](EVALS.md) covers retrieval recall, latency, token costs and how to separate calibration cases from held-out tests.

## How the system works

| Engineering question | What the code does | Start here |
| --- | --- | --- |
| Which data may a worker use? | Scope retrieval to permitted sources. Compare exact, lexical and hybrid search. Trace the chosen record back to its version. | [Source permissions](score/library.md#choose-what-the-project-can-use) · [Ranking](score/ranking.md) |
| What can an agent change? | Check tool arguments and grants. A Model Context Protocol (MCP) client can request a preview. The editor decides what to keep. | [Local MCP server](score/stdio.md) · [Registry](score/tools.py) |
| What happens when a worker stalls? | Give two workers the same revision and deadline. Cancel the other job on failure and recheck the revision before staging a choice. | [Orchestrator](score/orchestrator.py) · [Worker coordination](score/ensemble.py) |
| Where does inference run? | The local gateway checks model identity and validates structured choices. The hosted Worker validates its own responses and enforces a daily allowance. | [LangChain and Ollama](score/local_ollama.py) · [Gateway](score/gateway.py) · [Worker](cloudflare/service.mjs) |
| How do you diagnose a bad result? | Compare retrieved records, source choice, arguments and final action. Separate request time from the wait for playback. | [Trace a decision](score/trace.md) · [Failure codes](score/diagnostics.md) · [Timing](EVALS.md#time-a-reply-and-its-downbeat) |

**Compare model behavior.** All 480 requests in a [controlled study](planning/effect-study.md) passed format checks. On the 90 trials per configuration with a specified effect and matching descriptions, full Llama selected the requested effect 45 times, compact Llama 57 times and Clef Flash 81 times. Recount the saved results with `uv run --locked python tools/response_study.py --definitions`.

**Test retrieval.** Run `uv run --locked python -m score.chunk_trial`. With eight items per chunk, increasing overlap from two items to three recovered the only missing match. The search found all 13 expected occurrences. A check for any hit would have passed in both cases. [See which boundary hid the match](planning/chunking.md).

[AI systems service blueprint](planning/ai-systems-service-blueprint.html) · [Developer guide](docs/development.md) · [Agent instructions](AGENTS.md) · [Agent skills](LLMS.md#choose-a-skill-for-the-decision) · [Runbooks](runbooks/README.md)

## Run the studio locally

Music makes an execution trace audible. [Choosing a different source record](score/trace.md) moves a note an eighth note earlier. Changing an independent `if` to `elif` can silence a second part. Python builds the score, and the browser schedules events with Web Audio. The screen shows the same decisions with the volume down.

From the cloned repository, start the server and open the studio with one command.

```sh
uv run --locked --extra local python -m score.live
```

Keep the terminal open. If the browser stays closed, open [the local studio](http://127.0.0.1:8765/) or the address printed in the terminal. Use `--no-browser` to choose a tab, `--port 8766` to change ports or `--no-runner` to manage model servers yourself. Press Ctrl+C to stop.

| Mode | What runs |
| --- | --- |
| Offline | Run `uv run --locked python -m score.home` and open `rehearsals/index.html`. The browser plays the scores and recorded comparisons. Keep the folder together. |
| Local inference | The launcher can start an installed Ollama. For LM Studio, llama.cpp, MLX or vLLM, start the runner first. In **Free Play → Local AI studio**, choose **Find models** and **Test and use**. Compare up to two installed models or assign each a part. |
| Hosted inference | [Open the live studio](https://infratone.org/) to request a Cloudflare Workers AI response. [Set up your own Worker](docs/cloudflare.md) to manage the provider, relay and usage limits. |

[Mac and Windows setup](docs/setup.md) · [Check SQLite FTS5](docs/setup.md#check-the-interpreter-and-search) · [Choose a local model](docs/local-models.md) · [Rehearse with an agent](runbooks/local-models.md)

## Find your way around

[AI engineering](#ai-engineering-and-evaluation) · [Concurrency and data governance](#concurrency-and-data-governance) · [Computer science and design patterns](#computer-science-and-design-patterns) · [Tutorials](#tutorials-and-implementation)

**AI Lab** replays recorded examples. **Inside this take** also supports fresh trials when you connect a provider. The guides link each instrument or command to an experiment you can repeat.

### AI engineering and evaluation

| Area | What you learn | What you can test | Guide |
| --- | --- | --- | --- |
| AI Lab | AI system tradeoffs | Vary retrieval, token budgets, deadlines and tool grants in recorded scenarios. | [Listening guide](planning/learning.md) · [AI systems service blueprint](planning/ai-systems-service-blueprint.html) |
| AI evaluation | Trajectory evaluation | Check tool order, source arguments and stop state against policy. | [Compare four models](planning/listen-phrases.md) · [Find the ending](planning/chunking.md) · [Replay the judge](runbooks/judge.md) |
| Evals Lab · Inside this take | Evaluation design | Compare task success, response time and listener preference separately. | [Evals Lab](score/freeplay.md#inside-this-take) |
| Arrangement · Second Wind | Controlled model comparison | On the five tapes with a Call section, toggle Reply to hear what saved Cloudflare and MLX responses add to the same backing. | [Songs and lead sounds](score/second_wind.md) |
| Two arrangers | Multi-agent orchestration | Give two workers the same revision and a shared deadline. Test sibling cancellation. | [Compare two takes](score/ensemble.md) · [Hear the pickup](score/listening.md) |
| Local MCP server | Tool authority | Limit arguments and compare previews before applying an edit. | [Compare a reply and a groove](runbooks/coordinate.md#try-a-different-reply-in-free-play) · [Connect a client](score/stdio.md) |
| Local model | Inference gateways | Check model identity, validate a structured reply and enforce a deadline. | [Saved take](score/gateway.md) · [Browser preview](planning/local-reply.md) · [Model timings](planning/local-model-trial.md) |
| Recorded arranger | Context management | Check a request against current grants and saved preferences. | [First reply](score/suggestion.md) · [Preferences](score/context.md) · [Request controls](score/orchestrator.md) |
| Phrase search | Retrieval and reranking | Compare scoped BM25, TF-IDF, rank fusion and reranking. | [Search](score/search.md) · [Source library](score/library.md) · [Compare rankings](score/ranking.md) |
| Tape windows | Chunking and overlap | Change the stride until search finds a phrase that crosses a boundary. | [Four-note search](score/windows.md) |
| Hold the common tones | Ranking and provenance | Change one note and trace the chosen candidate back to its source. | [Voicing and retrieval](score/voicing.md) |
| Listening comparisons | Observability | Trace a missing event to source selection, validation or execution. | [Compare two takes](score/compare.md) · [Trace a note](score/trace.md) |
| Where did the plucks go? | Root cause analysis | Distinguish a wrong source from a skipped branch. | [Compare takes](score/decisions.md) |
| Blind listening | Cost and evaluation bias | Compare one and two workers under equal total token limits. | [Compare the routes](score/workers.md) |
| Design and research | Experimental design | Separate measured results from proposed experiments. | [Studio roadmap](planning/README.md) · [Engineering findings](planning/engineering-evidence.md) |

### Concurrency and data governance

| Area | What you learn | What you can test | Guide |
| --- | --- | --- | --- |
| Source library | Access control and provenance | Revoke a project’s access, rebuild the index and check the source digest before replay. | [Check source rights](score/library.md#choose-what-the-project-can-use) |
| Who plays next? | Concurrency and retries | Coordinate two workers and retry an edit once. | [Play the queues](score/relay.md) |
| One space left | Backpressure | Fill a two-slot queue and compare waiting, dropping and cancellation. | [Queue player and plain mix](score/queue.md) |
| First note in | Streaming and batching | Compare the first available event with a complete batch against a deadline. | [Event stream](score/stream.md) |
| Interlock | Scheduling algorithms | Run round robin and earliest deadline first on the same arrivals. | [Scheduling](score/interlock.md) |
| Signal rack | Queues and feedback | Map queue depth to filter cutoff. | [Map a signal](score/modulation.md) |
| Seven | Buffering and edit deadlines | Hear which bar can still accept a queued edit. | [Player and timing](docs/transport.md) |
| Trade phrases | Cancellation | Keep playback running while discarding a late answer. | [Play a duet](score/duet.md) |
| Python session | Optimistic concurrency | Reject a stale edit by checking snapshot identity and revision. | [Reshape an answer](score/exchange.md) |
| Arrangement desk | Change scope | Protect a part before merging a proposed rewrite. | [Write a piece](score/sketch.md) |
| Saved sessions | Idempotency | Retry an accepted edit and recover the same receipt. | [Window Seat sessions](score/session.md) |
| Soundscapes | Data integrity | Reopen a versioned JSON edit against its original tape. | [Four tapes and source scores](score/soundscapes.md) |
| Studio rack | State transitions | Preview, commit and undo a change to a draft. | [Tape and dial controls](score/rack.md) |

### Computer science and design patterns

| Area | What you learn | What you can test | Guide |
| --- | --- | --- | --- |
| Window Seat | Control flow | Compare two independent `if` statements with an `if` and `elif`. | [Instrument and keyboard controls](score/README.md) |
| One note early | Aliasing and mutation | Compare a shared list with a snapshot. | [Player, timing and transcript](score/reference/README.md) |
| Motif and order | Stacks and queues | Read a Python deque from opposite ends and compare the Java version. | [Lists and cubes](score/selector.md) · [Python and Java](docs/deques.md) |
| Note Atlas | Graph and tree traversal | Compare visit order and identify a dependency cycle. | [Follow a note](score/atlas.md) |
| Pattern editor | Priority queues and Visitor | Resolve equal priorities by insertion order and transform a tree. | [Track editor](score/patterns.md) · [Trace a note](score/note.md) |
| Build an instrument | Factories and shallow copies | Replace a family of parts and check which nested settings two copies share. | [Creational patterns](score/families.md) |
| Double Take | Decorator pattern | Swap a gate and a delay to hear which echoes survive. | [Structural patterns](score/patchbay.md) |
| Who gets the fill? | Chain of Responsibility, Observer and Mediator | Send one trigger to different recipients and trace each delivery. | [Behavioral patterns](score/routing.md) |
| Night Train | Composite pattern | Build an event tree with sequential and parallel parts. | [Editable score and renderer](scores/README.md) |
| Turnaround | Iterator state | Decide whether a rest consumes the next step. | [Iterator and chord](score/arpeggio.md) |
| Motifs | Dictionaries and immutability | Look up a frozen phrase and transform a copy. | [Phrase catalog](score/motifs.md) |
| Crossing point | Rational time and least common multiples | Find the next shared beat without accumulating rounding error. | [Phase and meter](score/phase.md) |
| Free Play | Bit masks and exhaustive testing | Compare the 254 playable calls and find rhythms that produce identical replies. | [Play the drawings](score/freeplay.md#play-the-drawings) · [Arrangement](score/freeplay.md#arrangement) |
| Afterglow | Indexing and signal mixing | Step through a chord and blend layers on one clock. | [Score and sound palette](score/afterglow.md) |

### Tutorials and implementation

| Area | What you learn | What you can test | Guide |
| --- | --- | --- | --- |
| Tutorials | Program tracing | Follow one Python decision to the event it changes. | [Walkthroughs and films](score/tour.md) |
| Studio development | Full-stack integration | Follow a Python event into Web Audio and regression tests. | [Code map and checks](docs/development.md) |
| Film tapes | Regression comparisons | Compare a source edit with the original at a fixed cue. | [Tape transfer and original recordings](score/tapes.md) |
| Audible Patterns | Reproducible builds | Trace a film to the Python operation, picture and score that produced it. | [Film catalog](score/catalog.md) |

## Build a song in Free Play

![Free Play with a starting mix, numbered call pads and a separate answer display](docs/free-play.png)

Tap a rhythm and choose **Play**. Change the drums, chords or melody with **Quick mix**. Open **Inside this take** to compare two responses against the same input. You can keep a response, change it by hand and replay the saved song offline.

![Loop mixer with keys on an arc and direct drum and reply choices](docs/key-arc.png)

Use the floating record in any of the 26 instruments to [bring a part into Free Play](score/freeplay.md#bring-a-part-from-an-instrument). **Original, then reply** keeps your timing and sound. **Rhythm into Transitions** uses your rhythm for a drop. In [Arrangement](score/freeplay.md#arrangement), edit sections or start from one of eleven [tapes](score/second_wind.md).

- **Share a mix.** The [full-view link](score/freeplay.md#send-a-mix) includes musical settings and leaves your written brief in the tab. A local address needs a running local studio.
- **Exchange a song.** Open **Developer docs → Song files** for a [16-bar example](planning/example-song.json) and its [JSON Schema](planning/song.schema.json).
- **Explore the instruments.** Choose **See tutorial** to follow the live controls, or [play the film studies](score/tapes.md#add-the-original-recordings-and-artwork) and compare them with the original recordings.

![Instrument cards illustrated with the patterns each player uses](docs/instruments.png)

## Hear a change

Build **Window Seat** with `uv run --locked python -m score window-seat` and open `rehearsals/window-seat.html`. At a step where both conditions hold, two independent branches can play both parts. An `elif` skips the second part when the first condition succeeds.

![Window Seat showing the guitar and pluck rings, active Python condition and edit controls](docs/window-seat.png)

Move an entrance and listen on the next pass. **Keep** saves the edit in this tab. **Undo** brings back the previous take. Reloading opens the version in the file.

## Play another example or export a song

Run one command at a time from the repository root. Each prints the path to its output.

```sh
uv run --locked python -m score one-note-early
uv run --locked python -m score window-seat -o rehearsals/window-seat.wav
```

The WAV contains the written arrangement. Browser edits stay in the open page. Choose a new output name to keep an earlier render. For setup help, see [local playback and recovery](docs/development.md#local-playback-and-recovery).

## Build a track

Edit a copy of [Night Train](scores/night-train.json) to change the order of the parts. The [score guide](scores/README.md) shows how to place two phrases side by side or play them together. Render the written score first for comparison.

```sh
uv run --locked python -m score.compose scores/night-train.json
```

For Window Seat, [save a proposed rhythm](score/session.md) from the command line to compare two full tracks and keep the version you prefer. The local session has its own history, separate from the browser tab.

For a video, use the [six film scores](tools/scores/README.md) or [nine short interludes](tools/bumpers/README.md). Edit the notes, instruments or timing and render a new take offline.

## Share the studio

- **Send a playable folder.** Run `uv run --locked python -m score.delivery`. Extract `rehearsals/delivery/studio-offline.zip` and open `index.html`. Keep the players, sounds and docs together.
- **Host the players.** [Choose a static site or a Node ZIP](docs/delivery.md). The browser plays the music and can generate rule-based answers.

## Make a contribution

[Developer guide](docs/development.md) · [Agent instructions](AGENTS.md) · [Music runbooks](runbooks/README.md) · [Studio plans](planning/README.md)

Bring a short phrase, the code that changes it and a way to hear the original again. [Contribution steps](CONTRIBUTING.md) cover review and source checks. [Choose a branch](docs/branches.md) for an experiment or a wider rehearsal. [Design decisions](DESIGN.md) explain the tradeoffs. [Studio issues](https://github.com/driftframestudios/code-to-score/issues) track upcoming work.

The [project license](LICENSE) covers the original project code. [Imported Audible Patterns material](score/reference/README.md) and the [film sources](film-sources/README.md) retain the [Apache 2.0 license](score/reference/LICENSE).
