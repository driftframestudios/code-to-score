# Code to Score

Code to Score is a local music studio for learning Python by making music. Change a rhythm, a data structure or a condition and hear which notes play. The instrument shows the Python behind the sound, so you can follow the same change with the volume down.

Build a song around a rhythm you tap, start with a written arrangement or ask a model for a new direction. Python builds the studio from the scores. Your browser plays the music and handles edits.

![Free Play with four editable music examples, numbered call pads and a separate answer display](docs/free-play.png)

[Play online](https://infratone.org/) · [Run locally](#run-the-studio-locally) · [Explore the instruments](#find-your-way-around) · [Work with a coding agent](AGENTS.md)

## Run the studio locally

[Set up an Apple silicon Mac, Intel Mac or Windows PC](docs/setup.md) · [Check Python and phrase search](docs/setup.md#check-the-interpreter-and-search)

Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Use a recent browser with Web Audio. The first run uses the network to fetch Python 3.12 and the locked dependencies as needed.

```sh
git clone https://github.com/driftframestudios/code-to-score.git
cd code-to-score
uv run --locked --extra local python -m score.live
```

Keep the terminal open while you play. The command builds the studio and starts a local server. When **Free Play** opens, tap a rhythm and press **Play** to hear an answer. Press Ctrl+C in the terminal to stop.

**If the browser stays closed**, open [the local studio](http://127.0.0.1:8765/) or copy the address printed in the terminal. Add `--no-browser` to choose the tab yourself, or `--port 8766` if another app uses port 8765.

For a folder you can play offline, run `uv run --locked python -m score.home` and open **rehearsals/index.html**.

### Build a song in Free Play

![Loop mixer with five keys on an arc, an A center key and direct drum and reply choices](docs/key-arc.png)

Write a call on the pads and hear a second part in the gaps. Open **Quick mix** to change the beat, chords or melody with six pads. Choose one of six drop styles for a fill, drop or breakdown. A connected model can write a phrase for it or suggest a new backing and answer. Open **Developer docs → Music words** for examples.

The floating record takes you to the drums, bass and section controls in your current mix. **Arrangement** lets you build a song around a loop, compare entrances and keep the take you like. Ask AI for a drop or choose one of six styles yourself. Save the song to replay a kept phrase offline. Pick from eleven tapes, starting with **Low Orbit**. Play **Cirrus** and mute Reply to hear the call on its own. **Lead sounds** compares four voices before a half-time bridge.

To score a video, render the [six film scores](tools/scores/README.md) or the [nine short interludes](tools/bumpers/README.md). The source includes the notes, instruments and timing for the film cuts. You can change a part and render a new take offline.

To exchange a song, open **Developer docs → Song files**. Download a [16-bar example](planning/example-song.json), compare mixes and check the [JSON Schema](planning/song.schema.json).

[Explore Free Play](score/freeplay.md) · [Play a drop](score/freeplay.md#play-a-drop-or-flourish) · [Arrange sections](score/freeplay.md#arrangement) · [Hear the Second Wind tapes](score/second_wind.md)

### Bring your own local model

The studio uses Qwen3 8B on Ollama as its reference. You choose which models to install. The launcher reuses Ollama or starts an installed copy on your computer. For other runners, start the server in your preferred app.

In **Free Play → Local AI studio**, select Ollama, LM Studio, llama.cpp, MLX or vLLM. Choose **Find models**, select a model and press **Test and use**. Listen to the test bar before asking for your own arrangement. Test a second model to compare answers or assign the bass and drums separately. Each selected model gets one turn per comparison. You decide when to ask again.

[Choose a model and check memory](docs/local-models.md) · [Rehearse with a coding agent](runbooks/local-models.md) · [Check a failed request](score/diagnostics.md)

### Hear a change

Free Play opens with **Low tide**, a soft half-time groove. Choose **Night drive** for a steadier kick or **Glass steps** for a bright two-step. Play a drop yourself or ask AI to write a melody. The player fits the phrase to your chords. **Repeat** brings it back over the next chord. [See what the controls change](score/freeplay.md).

Choose **See tutorial** beside Free Play, Play and write music or All instruments. The guide points to the live controls while you play. [Watch six film scenes](score/tour.md) to hear how a Python edit changes the music.

Listen to **Window Seat** or **Glass reply** and open its editor. Open **AI Lab** to compare two ways to arrange the same phrase or choose **All instruments** to browse by topic. The players run offline. Keep the folder together when you move it. Open **Developer docs** for the playback clock, editable Python examples, local inference and release instructions. The service blueprint and reading notes travel with the players.

Share a mix with **Full view** or copy the browser address. The link carries your [musical settings](score/freeplay.md#send-a-mix). The link leaves out your written brief. A local link opens on a computer running the studio at that address.

Select **Loop** to hear edits on each return. Clear it to finish the pass. In Window Seat, switch between a pair of bars and the song. Soundscapes can loop a passage or play through to the closing chord.

**Bring your music into Free Play.** Open the floating record in any of the 26 instruments. Choose **Original, then reply** to keep your sound and timing or **Rhythm into Transitions** to try a drop with your rhythm. [Return to the instrument or pick up your mix](score/freeplay.md#bring-a-part-from-an-instrument).

[Add the original film soundtracks and pictures](score/tapes.md#add-the-original-recordings-and-artwork) from this same checkout. The studio opens with editable studies even when you skip the recordings.

To build just the song below, run `uv run --locked python -m score window-seat` and open **rehearsals/window-seat.html**. Choose **Play from start** for the whole song or **Play** for the selected two bars.

![Window Seat playing bar 9 with guitar and pluck rings, the active Python condition, audition dials and the floating record](docs/window-seat.png)

The rings show where the guitar and plucks enter. Move an entrance and listen on the next pass. **Keep** saves the edit in this tab. **Undo** brings back the previous take. Reloading opens the version in the file.

## Find your way around

![Instrument cards with pictures drawn from the same musical patterns as the players](docs/instruments.png)

[Make music with an agent](LLMS.md) · [Five agent skills](LLMS.md#choose-a-skill-for-the-decision) · [Evaluate a reply](EVALS.md) · [Design and listening trials](planning/playing-by-ear.md)

| Area | What you can do | Where to start |
| --- | --- | --- |
| Tutorials | Build a song, compare replies or explore the instruments. Follow a phrase from Python to playback. | [Walkthroughs and films](score/tour.md) |
| Free Play | Tap a rhythm, choose voices and turn a loop into a song. | [Play the drawings](score/freeplay.md#play-the-drawings) · [Arrangement](score/freeplay.md#arrangement) |
| Second Wind | Follow a five-note phrase through four songs and compare lead sounds over the same beat. | [Songs and lead sounds](score/second_wind.md) |
| Inside this take | Hear how two models change the same bar. Compare rhythms and pick a transition offline. | [Evals Lab](score/freeplay.md#inside-this-take) |
| AI Lab | Compare how retrieval, prompt budgets, deadlines, worker costs and tool permissions change the music. | [Listening guide](planning/learning.md) · [AI systems service blueprint](planning/ai-systems-service-blueprint.html) |
| Afterglow | Follow the arpeggio into the second drop or blend in wobble, shoegaze and glitch. | [Score and sound palette](score/afterglow.md) |
| Double Take | Reorder a gate and delay, patch an instrument and hear how long its echoes last. | [Structural patterns](score/patchbay.md) |
| Who gets the fill? | Route one trigger to a bass, pad or rest and restore the previous arrangement. | [Behavioral patterns](score/routing.md) |
| Build an instrument | Replace a lead or a whole family, then hear which settings two copies share. | [Creational patterns](score/families.md) |
| Tape windows | Hear how the distance between search windows changes which endings you find. | [Four-note search](score/windows.md) |
| Film tapes | Play a study from each film, compare alternate takes and move a part into a new meter. | [Tape transfer and original recordings](score/tapes.md) |
| Note Atlas | Trace a note through a collection, find a missing ending and play a tree or a graph. | [Follow a note](score/atlas.md) |
| Who plays next? | Route four phrases, wait for a duet and retry a snare edit. | [Play the queues](score/relay.md) |
| Signal rack | Turn queue depth into a filter sweep and change the drum feel. | [Map a signal](score/modulation.md) |
| Turnaround | Break a chord into notes and decide whether a rest spends a step. | [Iterator and chord](score/arpeggio.md) |
| First note in | Hear when a streamed note is ready and when the whole phrase can start. | [Event stream](score/stream.md) |
| Interlock | Give two players the same queue and hear which notes miss their beats. | [Scheduling](score/interlock.md) |
| Hold the common tones | Keep three notes in place, change the fourth and trace the answer to its source. | [Voicing and retrieval](score/voicing.md) |
| Crossing point | Turn three notes against four beats and find the next shared downbeat. | [Phase and meter](score/phase.md) |
| Window Seat | Arrange guitar and glass plucks over a 96-bar song. Compare two independent `if` statements with `elif`. | [Instrument and keyboard controls](score/README.md) |
| Seven | Move the last pluck in a 7/8 loop. Hear which bar picks up the edit. | [Player and timing](docs/transport.md) |
| Motif and order | Audition a melody as a queue or a stack. Follow each note out of the deque. | [Lists and cubes](score/selector.md) · [Python and Java](docs/deques.md) |
| Soundscapes | Loop four arrangements, edit a passage and reopen your take. | [Four tapes and source scores](score/soundscapes.md) |
| Where did the plucks go? | Hear how the same rhythm changes when Python reaches a second condition. Compare two source bars and isolate the glass part. | [Compare takes](score/decisions.md) |
| Python session | Reverse a complete phrase in your own Python interpreter and preview the returned notes while the browser plays. | [Reshape an answer](score/exchange.md) |
| Trade phrases | Record two bars on the pads. Audition an echo or a local model’s harmony, then edit either part. | [Play a duet](score/duet.md) |
| Arrangement desk | Write eight bars from a brief, protect a part and rewrite the ending by hand or with the local model. | [Write a piece](score/sketch.md) |
| Studio rack | Tap a rhythm, adjust a delay and compare the next bar with the kept take. | [Tape and dial controls](score/rack.md) |
| Pattern editor | Build a second part with Python, try a suggested interval and save the take in this browser for 24 hours. | [Track editor](score/patterns.md) · [Trace a note](score/note.md) |
| Audible Patterns | Find the Python, sound and picture behind a film. See which pieces you can edit here. | [Film catalog](score/catalog.md) |
| One note early | See how changing a shared list shifts a melody against steady drums. | [Player, timing and transcript](score/reference/README.md) |
| One space left | Hear what a queue does when it fills. Compare waiting, dropping, cancellation and priority. | [Queue player and plain mix](score/queue.md) |
| Motifs | Play one melody over two grooves or move a whole chord by the same interval. | [Phrase catalog](score/motifs.md) |
| Night Train | Build a full song from reusable parts. Hear how an echo changes when you move a gate. | [Editable score and renderer](scores/README.md) |
| Saved sessions | Compare a rhythm over a whole song, keep a revision and reopen it later. | [Window Seat sessions](score/session.md) |
| Phrase search | Find an ending by note order or hear a pickup in the bar before it. | [Search](score/search.md) · [Source library](score/library.md) · [Compare rankings](score/ranking.md) |
| Two arrangers | Hear space and a pickup against the same guitar. Stage the one you want to keep. | [Compare two takes](score/ensemble.md) · [Hear the pickup](score/listening.md) |
| Recorded arranger | Inspect the selection, choose a mood and hear a suggestion against your saved take. | [First reply](score/suggestion.md) · [Preferences](score/context.md) · [Request controls](score/orchestrator.md) |
| Listening comparisons | Compare takes in both orders. Follow a missing note back to the choice that changed it. | [Compare two takes](score/compare.md) · [Trace a note](score/trace.md) |
| Blind listening | Compare a written rule, one arranger and two workers on the same phrase. Check whether the extra request changed the music. | [Compare the routes](score/workers.md) |
| Local model | Audition a rhythm from another part of the song. Try a fixed example first, then use LangChain and a locally installed model. | [Saved take](score/gateway.md) · [Browser preview](planning/local-reply.md) · [Model timings](planning/local-model-trial.md) |
| Local MCP server | Check where a drop lands, compare arrangements or prepare a Window Seat preview. | [Compare a reply and a groove](runbooks/coordinate.md#try-a-different-reply-in-free-play) · [Connect a client](score/stdio.md) |
| AI evaluation | Find a missing phrase, trace which tools ran and check a model’s verdict against a known answer. | [Compare four models](planning/listen-phrases.md) · [Find the ending](planning/chunking.md) · [Replay the judge](runbooks/judge.md) |
| Studio development | Follow a Python event into browser playback, audio export and testing. | [Code map and checks](docs/development.md) |
| Design and research | Explore plans for more instruments and agent coordination. | [Studio roadmap](planning/README.md) · [Engineering findings](planning/engineering-evidence.md) |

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

## Share the studio

- **Send a playable folder.** Run `uv run --locked python -m score.delivery`. Extract `rehearsals/delivery/studio-offline.zip` and open `index.html`. Keep the players, sounds and docs together.
- **Host the players.** [Choose a static site or a Node ZIP](docs/delivery.md). The browser plays the music and can generate rule-based answers.
- **Offer hosted AI.** [Set up Workers AI](docs/cloudflare.md) on your account or [connect your Node host](docs/cloudflare.md#serve-the-players-from-godaddy).

## Make a contribution

[Developer guide](docs/development.md) · [Agent instructions](AGENTS.md) · [Music runbooks](runbooks/README.md) · [Studio plans](planning/README.md)

Bring a short phrase, the code that changes it and a way to hear the original again. [Contribution steps](CONTRIBUTING.md) cover review and source checks. [Choose a branch](docs/branches.md) for an experiment or a wider rehearsal. [Design decisions](DESIGN.md) explain the tradeoffs. [Studio issues](https://github.com/driftframestudios/code-to-score/issues) track upcoming work.

The [project license](LICENSE) covers the original project code. [Imported Audible Patterns material](score/reference/README.md) and the [film sources](film-sources/README.md) retain the [Apache 2.0 license](score/reference/LICENSE).
