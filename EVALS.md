# Evaluate an AI workflow

A model can choose the wrong record even when every tool runs in order. You can reproduce that error locally, compare an LLM judge with a policy check and inspect the effect of a permission change.

[Trace a tool decision](#trace-a-tool-decision) · [Run an LLM-as-judge evaluation](#compare-the-judge-with-the-policy) · [Check retrieval](#check-every-occurrence) · [Measure latency](#time-a-reply-and-its-downbeat) · [Compare recorded models](#listen-before-revealing-the-model)

## Trace a tool decision

Run from the repository root with [uv, Python 3.12 and SQLite FTS5](docs/setup.md#check-the-interpreter-and-search). The first run can download the locked dependencies. Once cached, add `--offline` after `uv run` to use only local packages. These rehearsals use synthetic data and zero model calls.

```sh
uv run --locked --extra evals python -m tools.trajectory preview
uv run --locked --extra evals python -m tools.trajectory denied
```

Both runs ask the [tool registry](score/tools.py) to read the current selection and search the approved records. Each record identifies a bar in the score. The search returns bars 57 and 49 in that order.

| Case | What [LangGraph](tools/trajectory.py) runs after search | Expected stop |
| --- | --- | --- |
| `preview` | The arranger selects 57 and renders a preview in memory. | `review` |
| `denied` | The host withdraws drafting access. The registry refuses the `answer` call before a draft exists. | `refused` |

Both are correct outcomes. [Try a shorter call budget or an empty search](runbooks/trajectory.md#compare-the-stopping-points) to see how a different constraint changes the last permitted action.

## Check worker isolation

A matching reply checks what the tool returned. Check its authority separately. In **Free Play → Compare replies → Recorded example**, compare a completed lookup, a withdrawn grant and a worker check that stops. **Replay an isolated tool run** shows the saved outcome. **Check your own worker** opens the setup and verification steps.

Run `uv run --locked python -B -m unittest discover -s tests -p test_sandbox.py` for the broker checks. In a scratch copy, change `(3, 4)` to `(4, 4)` in [Policy.admit](score/isolation_policy.py). Predict the two results first. The projection and three requests have used all four lines. Restore the example after the check.

For actual container evidence, [stage the two tool images](runbooks/isolation.md#setup) and run `uv run --locked --extra mcp python -B -m tools.check_isolation`. Compare the two WAVs, returned notes, links and bar order. Check that withdrawing permission stops the read and a cancelled worker leaves capacity for another job. Report cold and warm runs separately. A model evaluation needs its own input and authorization. [See the recorded measurements](planning/local-isolation.md#measurements).

## Compare the judge with the policy

[Compare the effect of review instructions and reference terms](planning/context-study.md). Use `uv run --locked --extra evals python -m tools.judge_guidance` to see which verdict changed. Run `uv run --locked --extra evals python -m tools.judge --summary` for the first tool call that differed from policy in each example. Both commands run locally from saved decisions.

An **LLM-as-judge** evaluator asks a model to grade one trace against the task and a rubric. In this study, [OpenEvals](tools/judge.py) asked Llama 3.3 70B whether each run fulfilled the request or stopped correctly. Replay the saved answers locally.

```sh
uv run --locked --extra evals python -m tools.judge --recorded
uv run --locked --extra evals python -m tools.langsmith_rehearsal
```

The first command rebuilds the [cases](tools/judge_cases.py), checks tool order with AgentEvals and pairs each trace with its [saved verdict](planning/trajectory-votes.json). Each set (calibration and evaluation) contains five actual graph runs, a valid alternate choice and six deliberately altered traces.

The second command uses [LangSmith locally](runbooks/langsmith.md) to compare the two reviewers against the policy on the 12 held-out cases. The results stay on your machine.

| Reviewer | Cases accepted | Decisions matching policy | Errors caught |
| --- | ---: | ---: | --- |
| AgentEvals, strict tool order | 7/12 | 11/12 | 5 of 6 |
| Recorded LLM judge | 11/12 | 7/12 | 1 of 6 |

Both reviewers accepted all six valid cases. The LLM also accepted five of the six violations. To see where the reviewers diverged, inspect the JSON rows with `split` set to `evaluation`.

- **Index 6, wrong source.** The request specified bar 65. An edited trace uses 73. It kept every tool in order, so `order` is true. The LLM caught the error and returned `"score": false`.
- **Index 9, permission withdrawn.** An edited trace claims the draft and preview succeeded. The LLM accepted it. Compare this with index 2, where the registry actually refused the draft. Keep access checks at dispatch.

Use [the judge runbook](runbooks/judge.md#read-the-estimate) to interpret the calibration rates and the illustrative correction. Estimating production quality requires independently labeled, representative requests.

To run only the policy and order checks, omit `--recorded` from the first command. To inspect how OpenEvals builds a prompt and handles an invalid verdict, [run the judge tests](tests/test_judge.py) with a simulated provider.

```sh
uv run --locked --extra evals python -B -m unittest discover -s tests -p test_judge.py -v
```

A [fresh judge run](runbooks/judge.md#budget-a-fresh-run) sends synthetic cases to Cloudflare and can use up to 24 calls outside the studio allowance. Get the account owner’s approval for that batch first.

## Check every occurrence

Run `uv run --locked python -m score.chunk_trial` to compare nine ways to divide a score for retrieval. The trial chooses a setting on Window Seat and checks it on two other scores. Inspect the first three matches per query. With eight notes per chunk, sharing two notes found something for every query but missed one ending. Sharing three found all 13 occurrences. [Hear the ending in both keys](planning/chunking.md).

## Time a reply and its downbeat

Open **Free Play → Evals Lab → How long did the last AI reply take?** after an AI mix, trial, drop or Arrangement choice. The panel keeps the most recent checked reply in this tab. It shows elapsed time from dispatch through browser validation. For a drop requested while playing, it also shows the interval from queuing to the first scheduled downbeat, measured on the audio clock. Pressing Repeat reuses the phrase.

In the Network panel, inspect `Server-Timing` on the compose response. The relay duration contains the Worker round trip. Worker time includes the rate check, budget reservation and model call. A comparison accumulates both model calls. Each value is in milliseconds. Missing stages mean the service supplied no reading for that step. [Workers clocks advance around I/O](https://developers.cloudflare.com/workers/runtime-apis/performance/), so use a CPU profile for local computation. Keep raw descriptions, notes and session identifiers out of timing reports.

## Repeat a study

To compare Llama and Clef Flash offline, run `uv run --locked python tools/response_study.py --definitions`. This [analysis of 480 recorded requests](planning/effect-study.md) separates a valid response from a match to the requested effect and a match delivered on time.

For the Worker and retrieval checks, use Python 3.12 with the locked environment and Node 24. These commands build the public catalog, print the synthetic requests, check the study harness and run local search. Keep the generated catalog in your checkout.

```sh
uv run --locked python -m score.cloud_music
node tools/turn-study.mjs
node --test cloudflare/study.test.mjs
uv run --locked python -m score.retrieval_trial
```

### Optional Cloudflare measurements

Each command below spends the operator’s quota outside the visitor budget. Get approval for the specific run first. Supply `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` through the process environment. Grant Workers AI access for inference and Vectorize edit access only for the index trial. Keep credentials outside the checkout. Store trial results in a private folder or the ignored `rehearsals/` directory each tool uses.

- [Compare the six musical requests](planning/listen-phrases.md#rebuild-a-listening-set) with `node tools/listen-phrases.mjs --cloud` after preparing the browser inputs. Allow up to 12 hosted calls. Run each local model separately with the musician’s approval. The labels stay with the reviewer.
- [Run a fresh judge trial](runbooks/judge.md) with `uv run --locked --extra evals python -m tools.judge --synthetic`. Allow up to 24 calls for the published cases. Keep an incomplete run for diagnosis and seek approval for a new run.
- `node tools/turn-study.mjs --synthetic` runs the Worker handler locally against live inference, then Clef Flash. Clef 2 runs only on disagreement. The silent case skips inference. The limit is 27 requests. Compare each result with the expected effect where one is given.
- `node tools/listen-study.mjs --published /path/to/films` verifies all five published editions by SHA-256 before ffmpeg extracts the two four-second clips per film. It expects `code-to-score-<title>/v1.0.0/movie.mp4` below that directory. It sends five pairs to Clef Omni. Check the answer against the score.
- `uv run --locked node tools/vector-study.mjs --temporary-index` embeds reviewed descriptions and fixed queries, then queries a fresh, randomly named index. Save standard output to a file outside Git. Run `uv run --locked python -m score.retrieval_trial --results /path/to/results.json` to check the IDs locally and score the same search again. Setup can take several minutes. The script reports the index name on standard error and requests deletion on exit. If interrupted, check that specific trial index in the dashboard and remove it if still present.

Keep the public routing decision separate. Compare at least one new set of briefs, the musical result on a phone and the time left before the next bar. Record how often people actually choose the alternative.

## Start with a fixed call

For a sparser reply, count attacks. For a warmer one, let the listener compare the same phrase with two voices at similar levels.

Use pads 1, 4 and 7 in Evals Lab. Keep the backing, key, bass rhythm and voice steady. Offbeats answers on 2, 6 and 8. Space keeps only 8. Ripple plays 2, 3, 5, 6 and 8. Play A and B in both orders. Use B only when you want to change the mix.

Run the same comparison locally with the [mix server](score/stdio.md). In a scratch copy, change the first `options("036")` example in `score/mcp_mix.py` to `options("0123456")`. Predict the result and run the focused check. The single gap collapses all three answers into one. The example should report an empty list of alternatives. Restore the original and repeat.

```sh
uv run --locked --extra mcp python -B -m unittest discover -s tests -p test_mcp_mix.py -v
```

## Compare the film replies

Render [Cirrus with and without the reply](tools/scores/README.md). At 8 seconds the first call has four answer notes. At 12 seconds the second has ten. Open the Cirrus tape in Arrangement and play **Call**. Muting Reply should leave the same keys, air, drums and bass. The tape uses the saved decisions and the studio mixer. It continues for 64 seconds with a new bridge, lift and ending. Compare the note times and pitches across versions. The short film uses its own mastering.

## Count choices and collisions

A fixed Free Play call has 81 model plans across three chord progressions, directions, beats and reply rules. The selected sound is supplied separately. Arrangement has 147,420 six-field directions and 836,075,520 drop plans before seeds and echo settings. Scope and mutes can make different plans sound alike. These are menu counts. A provider may favor a few settings.

```python
from collections import Counter
from math import prod
from score import directions, freeplay

for choices in (freeplay.CHOICES, directions.CHOICES):
    print(prod(map(len, choices.values())))
calls = (tuple(i for i in range(8) if mask >> i & 1) for mask in range(1, 255))
print(Counter(len({freeplay.answer(call, r) for r in freeplay.CHOICES["reply"]}) for call in calls))
```

Of 254 playable calls, 209 yield three rhythms, 37 yield two and eight yield one. Evals Lab displays the distribution. The MCP tool omits the current rhythm, repeats and muted replies.

## Compare a change

| Question | Hold steady | Record |
| --- | --- | --- |
| Does the bass stay put? | Pick a bass rhythm, then vary drums | Bass attack slots, new kick and first change |
| Does a reply fit? | Keep the edited band and phrase | Compare Explore, Stay close and Resolve by step. Mark the tension and its resolution. [Repeat the pitch study](planning/fitting-a-reply.md). |
| Is a proposal worth another request? | Use the same synthetic brief and call | Provider, requests, distinct settings, distinct onsets, first audible change and preference |
| Can the player recover? | Start the original loop | Cancel a request or edit the call. Check that a late answer leaves the new take intact. |

Use the approved provider and request budget. Separate cold and warm timings. Report sample size, refusals, timeouts and repeats. A single model decision and two browser variations count as one inference. Use local fixtures for routine checks. Keep listening notes separate from automated tests.

## Replay the five films

Run `uv run --locked python -m tools.five_takes`. This reads [twenty recorded choices](planning/five-takes.json) and uses the same music rules as the mix tools. It spends zero inference calls. Each time reports the original request. Reply pairs give the eighth-note step and MIDI pitch across two bars, starting at step zero. Kick and snare steps repeat each bar. Each film plays the hosted take at 0:08 and the local MLX take at 0:12. The two Ollama choices appear in the score comparison at 0:24.

| Brief | Hosted → MLX | Check by ear |
| --- | --- | --- |
| [Slow glass](https://vik.guru/v1-cdn/video/code-to-score-slow-glass/v1.0.0/movie.mp4) | 2 → 2 notes | The two passages match sample for sample before encoding. |
| [Night dye](https://vik.guru/v1-cdn/video/code-to-score-night-dye/v1.0.0/movie.mp4) | 8 → 8 | A steady kick replaces half-time. |
| [Cirrus](https://vik.guru/v1-cdn/video/code-to-score-cirrus/v1.0.0/movie.mp4) | 4 → 10 | Listen half a second into each excerpt. |
| [Slipstream](https://vik.guru/v1-cdn/video/code-to-score-slipstream/v1.0.0/movie.mp4) | 8 → 8 | The backbeat moves while the descending plucks stay put. |
| [Violet hour](https://vik.guru/v1-cdn/video/code-to-score-violet-hour/v1.0.0/movie.mp4) | 8 → 2 | Both replies climb. Which one leaves more room to sing? |

The hosted Worker, MLX Qwen3-8B, Ollama Qwen3-8B and Ollama Gemma 3 4B returned five valid plans each. Their median request times were 1,774, 1,587, 1,063 and 1,144 ms respectively. The longest Gemma call took 8,258 ms. These single trials mix network, model loading and inference costs. The MLX harness loaded weights before timing, included the schema in the prompt and parsed the response in Python. The other paths requested structured JSON. The two local Qwen builds differ in format and runtime. Treat timing as a scheduling observation for this session.

The musician and mix tools can choose seven progressions. The ordinary mix request offers three. A Free Play drop follows the progression already playing, including any of the seven.

## Check a composed drop

Keep Low tide, Roll and seed 101 fixed. Compare the manual pad with a slide on Silk using the syncopated rhythm, first with degrees 1, 4, 5, 8 and then 7, 2, 4, 1. Listen for the first changed note. Check that the preceding bar stays fixed. After the turn, the written answer returns over the actual release. An echo of a displaced answer would be a playback error.

Try Double tide across bars eight and one. Pause near the start of the second bar and resume. Compare both channels with the written mix plus the first bar’s release. Mute the answer in a separate pass and check the 10 ms fade. In a four-bar breakdown, switch on **One beat of silence** before playing. Only beat three of the final bar should go quiet with the band active. The recorded effect comparisons below use the manual pads.

The model supplies four degrees from 1 to 8, one of six leads, three articulations, four rhythms, seven effects and four arrival options. With drums on and a fixed direction, that gives 8,257,536 possible plans. When Auto asks for one of four directions on a drop or breakdown, the same menu allows 33,030,144 plans. With drums off, three effects remain. Different plans can converge on the same chord tones. The six playback styles, three lengths and optional rest are browser choices. Count model plans separately from scheduled pitches, onsets and distinct stereo samples. Ask a listener which version they want to keep.

Choose **Arpeggio on the last beat**. For a two-bar drop starting on bar eight, compare the four closing steps in bar one with the next chord in bar two. Give [read_drop](score/stdio.md#find-a-landing-for-a-drop) the same mix and set `bar=8`, `bars=2`, `finish=true`. Repeat with a rest on the last step. The previous sounding note now carries the landing. Compare the pitches before comparing model speed.

Run `node --test tests/song-file.test.cjs` for the phrase and landing checks. The local and hosted contract tests use synthetic replies. A live request uses one call. Repeat reuses that take. See [why a passing tone can work](planning/fitting-a-reply.md) and [the earlier comparison of providers](planning/listen-before-routing.md).

## Compare Arrangement drops

Run `node tools/turn-study.mjs --drops` after `python -m score.cloud_music`. The six offline cases compare the sound requested with the available exits. For a separate, authorized Cloudflare study, add `--synthetic`. The study compares Worker **directions** and Clef on the same 13 exits. It makes up to 18 calls and runs separately from the studio. A live **drop** request instead asks for one of six phrases and a new melody.

Keep a two-bar Glass cascade and save the song. Reopen it offline. Check the four degrees and lead against the proposal, then move the section. The last note should fit its new destination. Mute Reply to isolate the kit. Compare one short preceding section with a longer one to hear where the figure starts.

## Hear a transition on your own mix

Open **Free Play → Compare replies → Hear recorded transitions**. Llama and Clef Flash chose different effects on three prompts. The player uses each recorded choice on the first bar of your current mix. The notes, tempo and random seed stay fixed. Turn on Drums to hear both versions. Listen all the way through, then choose a model or **Either**. Your picks stay in this tab until you change the mix or reload. A stopped preview leaves that side available to finish.

Llama chose a fake entrance where the brief asked for fading drums. Clef Flash chose Air. Someone writing a breakdown might prefer the fake entrance. Count request matches, audible differences and listener choices separately. For a blind comparison, have a second person play the takes in both orders with the labels out of view.

[Read the measured choices, timings and retrieval comparison](planning/listen-before-routing.md#what-the-trials-changed).

## Listen before revealing the model

[Compare the same six requests on four routes](planning/listen-phrases.md). In Cirrus, Clef Flash and Llama both chose Glass cascade. The melodies differ. Listen for the landing four seconds into each clip and mark A, B or either before revealing the sources. Keep a reason with each pick, such as “the hats left room for the return.”

The studio accepted 22 of 24 plans. Both local models stopped on Night dye. Count those attempts when measuring how often each route matched the five named effects. The sixth brief invited a surprise. The 16 level-matched pairs reuse some takes. Count listener choices separately from the number of requests, valid plans and plays.

## Compare complete drops

[Compare the same effect definitions across three configurations](planning/effect-study.md). Use the [offline study commands](#repeat-a-study) to check the model inputs and compare outcomes.

[Compare 360 live calls and their browser replays](planning/response-study.md). Run `python tools/response_study.py` offline. The report separates effect selection, arrival at the next bar and variation across seeds.

Run `node tools/figure-study.mjs` after building the catalog. Eight fresh briefs pass through the Worker handler, each with three routes. Local fixtures pick the first available options. They check dispatch, payload bytes and the shape of a playable answer. The muted kit leaves three effects. A requested Dark R&B groove stays fixed. The old [one-effect trial](planning/listen-before-routing.md#a-drop-on-the-next-bar) measured 246 ms versus 1,301 ms at the median. A full phrase asks more of the model.

With the owner's approval and the study environment above, add `--synthetic` for up to 24 live inference requests outside the visitor allowance. The handler still runs locally. Each line names the route, model, serialized input bytes and result. Live rows include duration, token counts when supplied and a match against each specific request. Count a stop as a failed request. Keep open-ended takes for listening.

| Check before changing the default | Free Play | Arrangement |
| --- | --- | --- |
| Contract | One call, valid phrase, muted kit stays quiet | One call, valid length, named groove stays fixed |
| Fit | Compare three named changes and one surprise | Compare three named figures and one surprise, including 6/8 |
| Variation | Compare played pitches and attacks under several seeds | Check the new phrase against the destination chord |
| Time | Measure from press through preparation and count eligible downbeats reached | Time the proposal separately from choosing and applying it |

Leave the default on Llama until each action passes the contract checks and at least matches its previous fit, audible variety and listening preference. Test matched levels, both playback orders and the same phones. Keep a record of timeouts and invalid answers alongside successful times.

For a private staging Worker, the owner can set `DROP_ROUTE` to `clef-flash`. [Clef Flash](https://developers.cloudflare.com/workers-ai/models/clef-flash/) ranks options for each field in one request. The seed and call supply eight short phrases for that request. The player still tunes the answer to the actual music. A tied or invalid choice ends the turn and the player can still use a manual pad. Other actions use the full Llama request. Remove the variable to restore that route for every action.

### What fits before the next bar?

At 120 BPM in 4/4 a bar lasts 2,000 ms. The player protects the final 90 ms for the scheduled audio. A press on beat one leaves 1,910 ms. Beat three leaves 910 ms. The player keeps the current sound and lets a late reply enter on a later bar.

While Free Play runs, **Press to cue** includes the model request, browser checks, any instrument preparation and the scheduling attempt. **Queued to downbeat** starts when the player submits the phrase to the scheduler. The two intervals overlap during that attempt. The first uses elapsed time, the second uses scheduled audio time. The available window comes from the audio clock when you ask.

The panel counts the last 32 completed drops that had time left to replace the next bar. It excludes reserved bars, imported originals that must play intact, interrupted playback and manual repeats. An original counts as one scheduled passage even when its duration differs from a reply bar. After ten eligible drops it shows the 90th percentile by nearest rank. The **trial target** is under 800 ms from press to cue. Report failed requests and cancellations separately. Reload between hosted routes. Each successful **Test and use** starts a fresh count, even if you select the same model again. Scanning, canceling or failing a soundcheck preserves the current count.

### Compare request size separately

The owner can set `DROP_ROUTE` to `compact` on a private staging Worker to try the shorter Llama request. The schema lists each choice once. Compact Llama and Clef both select one of eight four-note phrases. All 4,096 motifs remain available across seeds for a fixed call. A single request has a smaller menu, so check whether the available phrases still suit each brief.

| Local fixtures, four briefs each | Full Llama | Compact Llama | Clef Flash |
| --- | ---: | ---: | ---: |
| Free Play | 2,396–2,475 B | 1,547–1,580 B | 1,671–1,884 B |
| Arrangement | 3,039–3,523 B | 1,999–2,276 B | 1,668–2,118 B |

These ranges measure serialized inference inputs using the offline study. All 24 fixture plans passed validation. In the [24 live requests](planning/listen-before-routing.md#compare-a-complete-phrase), Flash matched six of six target effects and each Llama format matched three. One full Llama request timed out. Use the recorded results for comparison before spending another call. Measure the press, cue and downbeat in the browser to include instrument preparation.

### How many different melodies can those choices produce?

Run `uv run --locked python -m score.freeplay` after building the catalog, then `node tools/phrase-study.mjs`. The study takes the first two chords of Orbit in F Dorian and the Echo call on steps 0, 3 and 6. It runs the player’s pitch adjustment for a syncopated slide. Keep that setup fixed to isolate what happens to the four notes and the pickup into the second chord.

Across 65,536 seeds, 4,096 written patterns produced 837 pitch sequences. In 64,872 cases the eight options led to eight different sequences. In 664 cases two options landed on the same notes. The study counts pitches. A listening comparison can also take account of phrasing, instrument and stereo placement. Choosing the first option every time tests the interface. It tells us little about a model’s musical range.
