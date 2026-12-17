# Which take would you keep?

Listen for the place where one idea gives way to the next. In Free Play the change starts at two seconds. In Arrangement it starts with the clip and lands on the first beat of **Call** at four seconds. Mark A, B or either for each pair. A note like “the drums hid the return” helps explain a choice. Reveal the names after finishing the set. **Save my picks** downloads your choices, notes and both model names to a local JSON file. Unmarked pairs stay empty.

## What the routes produced

On December 15, 2026, the studio supplied six synthetic requests from its controls. Four used Free Play. The two Arrangement requests used Cirrus at 60 BPM in 6/8 and Night dye at 120 BPM in 4/4. Both tapes had two bars of **Hook** leading into **Call**. The preview fits the transition into those two bars even when a model asks for four.

| Request | Target | Clef Flash | Llama 3.3 70B | Gemma 3 4B | Qwen3 8B |
| --- | --- | --- | --- | --- | --- |
| Three softer repeats, drums muted | Echo | Echo | Air | Air | Echo |
| Bring back the beat at half speed | Half-time | Half-time | Half-time | Echo | Roll |
| Fade to chords | Air | Air | Half-time | Air | Swell |
| Surprise me | Open | Roll | Swell | Echo | Roll |
| Cirrus, falling notes in threes | Glass cascade | Glass cascade | Glass cascade | Double tide | Afterimage |
| Night dye, two rushes of hats | Double tide | Double tide | Double tide | Stopped | Stopped |

| Route | Valid plans | Named effects matched | Distinct effects across valid takes | Median time for valid plans |
| --- | ---: | ---: | ---: | ---: |
| Clef Flash | 6/6 | 5/5 | 6 | 300.5 ms |
| Full Llama | 6/6 | 3/5 | 5 | 1,698.5 ms |
| Gemma | 5/6 | 1/5 | 3 | 2,041 ms |
| Qwen | 5/6 | 1/5 | 4 | 2,715 ms |

The target checks the transition name alone. On Cirrus both hosted routes chose the falling glass sound. Flash proposed scale degrees 2, 4, 5 and 7. Llama proposed 3, 5, 6 and 8. Those are two different musical proposals behind the same score. Both local Night dye requests stopped with the adapter’s `reply` code. They count as misses. The code gives us too little evidence to identify the cause. Keep the two failures for a focused local check before widening the choice of models.

**Keep the current hosted route while listeners compare the clips.** Flash deserves a longer trial. In these six requests it always returned within 400 ms. The sample includes one take per request and route, with zero listener votes. Music that matches a label can still crowd the singer or cut a good phrase short.

## What the clock measures

The [earlier phrase trial](listen-before-routing.md#compare-a-complete-phrase) isolated the handler. This run captured the actual request from the exported page, including any style hint the controls add. It reused several earlier phrases. These are rehearsal cases. Reserve separate music and prompts for a held-out evaluation.

The [browser study](../tools/listen-phrases.mjs) ran the Worker handler locally with a one-call allowance and live Cloudflare inference, alternating which hosted route went first. Llama chose individual notes. Flash selected one of eight prepared figures. Their times include the API trip and response validation. The public relay, instrument preparation and playback sit outside that timer.

The [local study](../tools/listen_phrases.py) ran one installed Ollama model at a time with the studio’s LangChain adapter. Timing started after discovery and the identity check, immediately before composing each request. The first generation for each model counts. Each route had one attempt per request. The local and hosted times describe different hardware, request formats and runtime conditions.

## Rebuild a listening set

Use a fresh scratch copy with Python 3.12, the latest Node 24.x patch, FFmpeg and Chromium. Keep the generated files in its ignored `rehearsals/` directory. The browser uses the saved decisions and spends zero model calls.

```sh
uv run --locked python -m score.cloud_music
uv run --locked python -m tools.first_edit
npm install --prefix rehearsals --ignore-scripts --no-audit --no-fund playwright@1.62.1
node rehearsals/node_modules/playwright/cli.js install chromium
node tools/listen-phrases.mjs replay
uv run --locked python -m tools.listen_phrases --replay
```

Open `rehearsals/listening/index.html`. The browser compares six fresh control inputs with the fingerprint of the [saved trial](listening-takes.json), then renders the recorded decisions. Each clip takes about eight seconds to play through. Python reports which effects matched and how many distinct choices each route made. If a browser misses an audio block, the recorder retries that take up to twice. Repeating the replay commands reuses finished captures. Use a fresh folder after changing the mixer.

## Collect fresh decisions

Start a separate scratch rehearsal. After installing the same dependencies and building the players, run `node tools/listen-phrases.mjs inputs` to save the six requests.

With the account owner's approval and the [study environment](../EVALS.md), `node tools/listen-phrases.mjs --cloud` spends up to 12 calls outside the visitor allowance. Each route gets the same input. The harness keeps the expected label separate. Keep a partial run for diagnosis. Build comparisons from complete sets of six results per model. Every new paid run needs its own approval.

For a local comparison, run the following with the [local Ollama setup](local-reply.md#ask-the-local-model). Choose an installed model name for each run. Each command requests six decisions.

```sh
uv run --locked --extra local python -m tools.listen_phrases gemma3:4b
uv run --locked --extra local python -m tools.listen_phrases qwen3:8b
```

Render the saved decisions offline. If Chromium misses an audio block, repeat only the capture command. It keeps completed takes and spends zero calls.

```sh
node tools/listen-phrases.mjs capture
uv run --locked python -m tools.listen_phrases --kit
```

Open `rehearsals/listening/index.html` alongside its WAVs. The browser plays the first proposal through the studio mixer. The capture takes eight seconds of stereo at 48 kHz. FFmpeg fades the cut edges and applies one gain per clip. This set yielded 22 WAVs at −18.0 LUFS integrated with a maximum true peak of −3.2 dBTP. All 16 pairs use Flash on one side, eight on A and eight on B. Several pairs reuse the same recording. Count listeners and briefs separately from the number of plays.
