# Does a second arranger help?

Run `uv run --locked python -m score.workers`. Open the printed folder’s **listen.wav**. The offline rehearsal compares a written rule and two scripted examples. It uses the project’s existing instruments. Leave **reveal.json** closed until you finish listening.

**Listen for a change of direction in the glass answer and space before the next guitar entrance.** The guitar borrows the rhythm of Window Seat bars 9–10. In each eight-second excerpt the guitar plays first and the glass answers in bars 3–4. The four-bar backing stays in C at 120 BPM.

| Pair | Start A | Start B | Prefer A, B, either or neither | What would you keep or edit? |
| --- | ---: | ---: | --- | --- |
| 1 | 0 s | 8.5 s | | |
| 2 | 17 s | 25.5 s | | |
| 3 | 34 s | 42.5 s | | |

The comparison randomizes the order of pairs and the two positions in each pair. It matches stereo RMS across all clips. For a second pass, listen in reverse order using the times above. Two routes can return exactly the same music. Record a tie when you hear one.

## Use the local model

Follow the [gateway setup](gateway.md) to prepare the pinned Qwen3 8B model, local-only service and optional Python packages. Run both orders from the repository root. Each command creates a fresh folder.

```sh
uv run --offline --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 python -m score.workers --local
uv run --offline --locked --with langchain-core==1.9.4 --with langchain-ollama==1.2.0 python -m score.workers --local --split-first
```

The first route always runs an ordinary function. The second command reverses the order of the two model routes. A first request can pay the model load cost. A change of context size can also trigger a reload. Check each request’s load time before attributing a difference to specialization.

## Read the key after listening

`pairs` lists each pair’s A and B routes. `trials` records the drafts, glass entrances in eighths from the opening, MIDI notes and any conflicts. `accepted` and `preference` start empty. Only the musician can record those decisions. To continue in the [duet](duet.md), enter the proposed notes by hand. In C, the five pads correspond to MIDI 60, 62, 64, 67 and 69. Eighth 16 starts bar 3. The comparison writes only review files.

- **function** keeps alternate guitar attacks and mirrors the pitches.
- **single** chooses a rhythm and a pitch contour together.
- **split** gives one worker the rhythm and another the pitch contour. Here harmony means the notes in the reply over fixed chords. Both workers receive the same score revision, call, brief and locked parts. The [local gateway](local_ollama.py) admits one inference at a time. The second worker queues while the first runs.

One request gets a 2,048-token context including a 96-token reply allowance. Each split request gets 1,024 including 48 for the reply. Both model routes share the same ceiling per arrangement. Each route gets 45 seconds for its whole turn, including queueing and rendering. The fixed rule spends zero model tokens. The offline examples exercise the merge and audio path with scripted choices. Use local runs to compare model behavior.

A worker can choose only values in its assigned fields. A complete pair merges in score order. Duplicate ownership, even two claims on the bass, leaves the competing suggestions separate. The live schemas keep the bass locked. Cancelling a turn cancels both tasks. A stalled or invalid reply leaves valid independent drafts in the key. An incomplete comparison produces a report alone.

## Compare costs

- `seconds` runs from dispatch through validation and rendering. The shared instrument bank is prepared first. `jobs` records queue and provider durations in seconds and token counts where available. Missing measurements stay unknown.
- `peak_traced_bytes` measures the peak allocations that Python’s tracer sees during the turn, including the rendered excerpt. The separate model process, already prepared instruments and untracked native allocations fall outside this figure. Tracing itself adds overhead.
- `missed_jam_entry` compares readiness to the duet player’s scheduling cutoff. `missed_at_request_start` asks how many reply attacks would already have passed if the guitar had started with the request. Each eighth lasts 0.25 seconds. This compares the measured ready time against the score. The offline WAV plays every scheduled note. An incomplete score leaves this estimate empty.
- Keep the single arranger as the starting point. Compare more phrases and repeat the blind choice across listeners before trading extra requests for a musical benefit. Record declined takes and corrections alongside preferences.

### Two runs on one local machine

Both model routes chose Echo and Mirror in each order. Their stereo samples matched exactly within each run. Both used the last eighth, while the written rule left it free. The extra request nearly doubled the input tokens. The faster route changed with run order.

| Model order | Route | Ready in seconds | Queue in seconds | Load in seconds | Input / output tokens | Peak traced MiB | Attacks already past |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Both | Function | 0.011 | — | — | 0 / 0 | 13.67 | 0 |
| Single first | Single | 4.474 | <0.001 | 3.284 | 244 / 16 | 15.12 | 1 |
| Single first | Split | 4.060 | 3.269 | 2.325 | 484 / 18 | 13.95 | 0 |
| Split first | Split | 3.543 | 2.733 | 1.781 | 484 / 18 | 15.19 | 0 |
| Split first | Single | 3.257 | <0.001 | 2.081 | 244 / 16 | 13.88 | 0 |

The split rows sum both requests’ provider measurements. Queue time overlaps the first request. The pinned model and all jobs stayed within budget. The two runs had no ownership conflicts. The editor has yet to choose a take.

The duet reserves 90 ms before bar 3, so a live player would need the reply before 3.91 s. The first two model turns missed that window. Only the 4.474 s turn also passed the first scheduled attack at 4.25 s. Both turns in reverse order finished before 3.91 s. This replay measures software readiness, with speaker latency left to a device check.

## Check a conflict in Python

In a scratch copy of [the merge](workers.py), change only the second draft in the first example from `{"harmony": "rise"}` to `{"rhythm": "late"}`. Predict which field survives and where the competing proposals appear. Run `uv run --locked python -B -m unittest discover -s tests -p test_workers.py -v`, restore the example and run again.

[Agent design](../planning/agent.md#compare-workers-and-inspect-the-result) · [Return to Code to Score](../README.md)
