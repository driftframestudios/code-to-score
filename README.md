# Code to Score

Code to Score gives you working Python code for building, running and evaluating AI workflows. Trace how a request finds its evidence, what tools can change and how workers share a deadline. Reuse those components or study the queues, shared state and scheduling in smaller examples.

Music makes those decisions visible and audible. Python turns score data and rules into timed notes, NumPy helps synthesize and mix audio, and the browser schedules playback with Web Audio. Change one rule and compare what reaches the player against the same backing.

[Open the live interactive site at infratone.org](https://infratone.org/)

[Run locally](#run-the-studio-locally) · [Explore the code](#how-the-system-works) · [Learning map](#find-your-way-around) · [Developer docs](https://infratone.org/developer) · [Guide a coding agent](LLMS.md)

<details>
<summary>See how a Python queue changes a chord</summary>

![Signal Rack with the current queue depth, filter cutoff and expanded Python mapping](docs/queue-to-chord.png)

In [Signal rack](https://infratone.org/modulation), each item you add to a queue raises the filter cutoff and brightens the chord. Open **See how queue length changes the sound** to inspect the Python rule. [Read the source guide](score/modulation.md).

</details>

## Run the studio locally

Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first run can download Python 3.12 and the locked Python packages. Use the same checkout for both paths.

### Start with recorded examples

```sh
git clone https://github.com/driftframestudios/code-to-score.git
cd code-to-score
uv run --locked --extra local python -m score.live --no-browser --recorded-only
```

Open the address printed in the terminal. Choose **AI Lab** to replay a recorded decision, **Signal Rack** to inspect a Python rule, or **Quick mix** in Free Play to hear a rule-based reply. Press Ctrl+C to stop the server. For a portable copy, run `uv run --locked python -m score.home` and open `rehearsals/index.html`.

Recorded mode serves the players with model discovery and requests off. For a fresh model reply, connect a model you manage or [prepare an isolated Ollama worker](runbooks/isolation.md#setup). Phrase lookup and mix tools have [their own isolation options](runbooks/isolation.md#prepare-and-verify-the-tools). Your browser plays the result, and you choose which edit to keep.

<a id="choose-where-to-run-a-model"></a>

### Add live Qwen

1. Install [Ollama](https://ollama.com/download) and [start it in local-only mode](docs/setup.md#optional-local-arranger). In another terminal, use `ollama list` to see your models. If Qwen is missing, run `ollama pull qwen3:8b`. Check free disk space for the [model download](https://ollama.com/library/qwen3:8b) and available memory before running it.
2. Stop the recorded session with Ctrl+C. Run `uv run --locked --extra local python -m score.live --no-browser --no-runner` from the checkout to connect to your running service. Open the printed address.
3. In **Free Play → Local AI studio**, choose Ollama as the runner, select **Find models**, and choose `qwen3:8b`. Select **Test and use**, then **Play test bar** to hear the checked reply.

The checkout command installs the Python packages that connect to a runner. Ollama and its model files have their own setup. To let Code to Score manage an installed Ollama, run `uv run --locked --extra local python -m score.live`. Use the [local model guide](docs/local-models.md) for other runners, model identity and memory profiles.

<details>
<summary>See where to choose a local runner</summary>

![Free Play model picker showing the runner, memory profile, and Find models button before a runner connects](docs/local-model-picker.png)

This capture shows the picker before a runner connects. **Find models** reads the runner’s list. **Test and use** sends a short check after you choose an installed model.

</details>

If the studio address or audio gives you trouble, [check local startup](docs/setup.md#fix-local-startup). If the page works and a model needs attention, [check the runner and soundcheck](docs/local-models.md#resolve-a-model-setup-problem). For live cloud replies, the [hosted studio](https://infratone.org/) uses its own Workers AI service.

## How the system works

Start with a recorded request or use the source directly. The [interactive service blueprint](https://infratone.org/planning/ai-systems-service-blueprint?example=window-seat) follows a request from the evidence it can read to the edit a person can hear and keep. [Read the blueprint source](planning/ai-systems-service-blueprint.html).

| Engineering question | What you can inspect or reuse |
| --- | --- |
| Which records may the AI use? | Check access before ranking phrases, trace the chosen record to its version and see how the system fits selected evidence into a fixed budget. [Source library](score/library.md) · [Search and ranking](score/ranking.md) · [Context and saved preferences](score/context.md) |
| What can an agent change? | Follow LangGraph through the tool registry and its permission checks. Connect a local client through the Model Context Protocol (MCP) to ask for a preview. The editor decides what enters the score. [Tool registry](score/tools.py) · [LangGraph replay](runbooks/trajectory.md) · [Local MCP server](score/stdio.md) |
| How do workers coordinate? | Give two workers the same revision and deadline. If one fails, the coordinator cancels its sibling. The session checks the revision again before staging a proposal. [Request controls](score/orchestrator.md) · [Worker coordination](score/ensemble.md) |
| How does the system serve a model? | Follow LangChain and Ollama through the local model gateway, or inspect how the hosted Worker validates a compact reply and enforces its own allowance. Reproduce a smaller menu of choices and see where it limits possible answers. [Local model adapter](score/local_ollama.py) · [Gateway](score/gateway.md) · [Cloudflare Worker](cloudflare/service.mjs) · [Compact reply study](EVALS.md#compare-request-size-separately) |
| How do you find a bad decision? | Compare the retrieved record, tool arguments and final action. Measure the time to get an answer separately from the wait until the next bar can play it. [Trace a note](score/trace.md) · [Failure codes](score/diagnostics.md) · [Time a reply](EVALS.md#time-a-reply-and-its-downbeat) |

### Use the code outside the studio

Read the examples on GitHub or point a coding agent at the [agent guide](LLMS.md). Follow how [Composite](scores/README.md) combines notes and phrases into a tree, [Visitor](score/note.md) applies different operations to notes in a pattern, or [Memento](score/routing.md) captures settings you can restore. Use the [film sources](film-sources/README.md) to follow how timed cues join the code view, camera and sound.

To make music with a local agent, [connect an MCP client](score/stdio.md) and ask for an alternate rhythm on a mix you choose. To run the hosted version, give your agent the [Cloudflare runbook](runbooks/cloudflare.md). It covers Workers AI deployment, account choices and checks. The [Vectorize experiment](docs/cloudflare.md) is a separate example for teams that want to compare vector search with the shipped local phrase search.

## Run an evaluation locally

Run these from the checkout root. They use synthetic inputs and saved model verdicts and run locally with trace uploads off.

```sh
uv run --locked --extra evals python -m tools.trajectory denied
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

- **Replay a permission change.** The host withdraws access after retrieval. Look for `refused` at the draft step. Change `denied` to `preview` to follow the same search to `review`.
- **See what each evaluator misses.** In a held-out example, an agent calls every tool in order and picks the wrong record. The order check accepts the trace. The saved LLM judge flags it, then misses a separate example that proceeds after permission is withdrawn. Follow the [cases and policy](EVALS.md#compare-the-judge-with-the-policy) or run `uv run --locked --extra evals python -m tools.judge --recorded` to inspect the saved verdicts.

[Evaluation guide](EVALS.md) · [Local LangSmith rehearsal](runbooks/langsmith.md) · [Test another judge](runbooks/judge.md)

## Find your way around

[AI engineering](#ai-engineering-and-evaluation) · [Concurrency and data governance](#concurrency-and-data-governance) · [Computer science and design patterns](#computer-science-and-design-patterns) · [Tutorials](#tutorials-and-implementation)

**AI Lab** replays recorded examples. **Compare replies** also supports fresh trials when you connect a provider. The guides link each instrument or command to an experiment you can repeat.

### AI engineering and evaluation

| Area | What you learn | What you can test | Guide |
| --- | --- | --- | --- |
| AI Lab | AI system tradeoffs | Vary retrieval, token budgets, deadlines and tool grants in recorded scenarios. | [Listening guide](planning/learning.md) · [Interactive service blueprint](https://infratone.org/planning/ai-systems-service-blueprint) |
| AI evaluation | Trajectory evaluation | Check tool order, source arguments and stop state against policy. | [Compare model choices](planning/listen-phrases.md) · [Find the ending](planning/chunking.md) · [Replay the judge](runbooks/judge.md) |
| Compare replies · Evals Lab | Evaluation design | Compare task success, response time and listener preference separately. | [Evals Lab](score/freeplay.md#inside-this-take) |
| Arrangement · Second Wind | Controlled model comparison | On a tape with a Call section, toggle Reply to hear what saved Cloudflare and MLX responses add to the same backing. | [Songs and lead sounds](score/second_wind.md) |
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
| Glyphs & Grooves | Unicode segmentation and event scheduling | Turn emoji into a score, compare image labels and export synchronized film cues. | [Follow a symbol](score/glyphs.md) |
| Trade phrases | Cancellation | Keep playback running while discarding a late answer. | [Play a duet](score/duet.md) |
| Python session | Optimistic concurrency | Reject a stale edit by checking snapshot identity and revision. | [Reshape an answer](score/exchange.md) |
| Arrangement desk | Change scope | Protect a part before merging a proposed rewrite. | [Write a piece](score/sketch.md) |
| Saved sessions | Idempotency | Retry an accepted edit and recover the same receipt. | [Window Seat sessions](score/session.md) |
| Soundscapes | Data integrity | Reopen a versioned JSON edit against its original tape. | [Tapes and source scores](score/soundscapes.md) |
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
| Turnaround | Iterator state | Follow a chord around the tour wheel. Decide whether a rest consumes the next step. | [Iterator and chord](score/arpeggio.md) |
| Motifs | Dictionaries and immutability | Look up a frozen phrase and transform a copy. | [Phrase catalog](score/motifs.md) |
| Crossing point | Rational time and least common multiples | Use exact fractions to find the next shared beat. | [Phase and meter](score/phase.md) |
| Free Play | Bit masks and exhaustive testing | Compare replies, edit an [arpeggio](score/freeplay.md#play-the-arpeggiator) and hear how a drop resolves. | [Play the drawings](score/freeplay.md#play-the-drawings) · [Arrangement](score/freeplay.md#arrangement) |
| Afterglow | Indexing and signal mixing | Rearrange five songs from the same bank of coded instruments. | [Score and sound palette](score/afterglow.md) |

### Tutorials and implementation

| Area | What you learn | What you can test | Guide |
| --- | --- | --- | --- |
| Tutorials | Program tracing | Follow one Python decision to the event it changes. | [Walkthroughs and films](score/tour.md) |
| Studio development | Full-stack integration | Follow a Python event into Web Audio and regression tests. | [Code map and checks](docs/development.md) |
| Film tapes | Regression comparisons | Compare a source edit with the original at a fixed cue. | [Tape transfer and original recordings](score/tapes.md) |
| Audible Patterns | Reproducible builds | Trace a film to the Python operation, picture and score that produced it. | [Film catalog](score/catalog.md) |

## Build a song in Free Play

![Free Play with a starting mix, numbered call pads and a separate answer display](docs/free-play.png)

Tap a rhythm and choose **Play**. Change the drums, chords or melody with **Quick mix**. Open **Compare replies** to hear the current reply and an alternative against the same rhythm. You can keep a response, change it by hand and replay the saved song offline.

![Loop mixer with keys on an arc and direct drum and reply choices](docs/key-arc.png)

Use the floating record on an instrument to [bring a part into Free Play](score/freeplay.md#bring-a-part-from-an-instrument). **Original, then reply** keeps your timing and sound. **Rhythm into Transitions** uses your rhythm for a drop. In [Arrangement](score/freeplay.md#arrangement), edit sections or start from a [tape](score/second_wind.md).

- **Share a mix.** The [full-view link](score/freeplay.md#send-a-mix) includes musical settings and leaves your written brief in the tab. A local address needs a running local studio.
- **Exchange a song.** Use the [interactive song-file guide](https://infratone.org/planning/song-guide) for a walkthrough with the [example JSON](planning/example-song.json) and [schema](planning/song.schema.json).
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

For a video, use the [film scores](tools/scores/README.md) or [short interludes](tools/bumpers/README.md). Edit the notes, instruments or timing and render a new take offline.

## Share the studio

- **Send a playable folder.** [Build compact ZIPs](docs/delivery.md) or use `uv run --locked python -m score.delivery --readable` for a Python-only preview. Extract `rehearsals/delivery/studio-offline.zip` and open `index.html`. Keep the players, sounds and docs together.
- **Host the players.** [Choose a static site or a Node ZIP](docs/delivery.md). The browser plays the music and can generate rule-based answers.

## Make a contribution

[Developer guide](docs/development.md) · [Agent instructions](AGENTS.md) · [Music runbooks](runbooks/README.md) · [Studio plans](planning/README.md)

Bring a short phrase, the code that changes it and a way to hear the original again. [Contribution steps](CONTRIBUTING.md) cover review and source checks. [Choose a branch](docs/branches.md) for an experiment or a wider rehearsal. [Design decisions](DESIGN.md) explain the tradeoffs. [Studio issues](https://github.com/driftframestudios/code-to-score/issues) track upcoming work.

The [project license](LICENSE) covers the original project code. [Imported Audible Patterns material](score/reference/README.md) and the [film sources](film-sources/README.md) retain the [Apache 2.0 license](score/reference/LICENSE).
