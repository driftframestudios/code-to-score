# Can the next bar wait for a model?

Keep the recorded arranger available and let the musician audition model suggestions separately. Both local models missed an entry when starting cold. Even the fastest valid response still needs time for audio preparation.

On 14 December 2026 we ran [three Window Seat requests](../score/gateway.md) on a 24 GiB Apple M4 Pro. We used the same messages, revision zero, bars 9–10, source permissions, 2,048-token window, 96-token reply limit and 45-second deadline. Each task began with unloaded weights and repeated with resident weights. A fresh load can use the operating system’s file cache.

## Time to a validated proposal

Milliseconds from starting the trial through the score check. A bar lasts 2,000 ms. The timings exclude Python startup, checkpoint verification, rendering and device playback.

| Request | Ollama cold | Ollama warm | MLX cold | MLX warm | Source in both runs | Comparison |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Sparse | 1,408 | 207 | 2,700 | 509 | 89 | Matches the reference on steps 1 and 4 |
| Together | 2,706 | 213 | 1,376 | 590 | 73 | Doubles the guitar and adds two attacks. The reference uses 65. |
| Push | 2,173 | 214 | 1,176 | 591 | 49 | Uses step 6. The reference uses steps 5 and 7 in the second half. |

All twelve choices passed the receiver. Only Sparse matched the reference. The other choices give the musician legitimate alternatives to compare. In an earlier Ollama run, the first cold Sparse request took 4,110 ms and Push took 1,928 ms. Treat the values as observations on this machine. Leave the playing bar alone until the player accepts a prepared change.

## Where the time went

Times below are milliseconds for the same trials. Each cell gives cold / warm. The local Ollama queue took under 0.1 ms without competition. MLX used a dedicated process with direct calls. The final validation took under 1 ms throughout.

| Request | Ollama load | Prompt | Generation | MLX load | Prompt estimate | Decode after first token |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sparse | 775 / 1 | 445 / 24 | 167 / 164 | 1,060 / resident | 1,189 / 368 | 140 / 140 |
| Together | 2,047 / <1 | 462 / 25 | 175 / 170 | 625 / resident | 561 / 449 | 140 / 140 |
| Push | 1,539 / 1 | 452 / 23 | 164 / 173 | 518 / resident | 479 / 449 | 139 / 141 |

[Ollama 0.40.22](https://docs.ollama.com/api/chat) reported load, prompt and generation durations. The [MLX runner](../tools/compare_mlx.py) estimates prompt time from token throughput. MLX used greedy decoding and a fresh prompt. Ollama could reuse the repeated prompt. Client setup, transport and admission add time. The providers use different chat formatting, quantizations and decoding constraints.

## Choose a route

Use [ChatOllama](https://docs.langchain.com/oss/python/integrations/chat/ollama) for the studio. It accepts a response schema, supports the local Mac and Windows routes and returned the repeated requests quickly. The test used [Qwen3 8B Q4_K_M](https://ollama.com/library/qwen3:8b) with thinking disabled. A separate service and its client ran under a loopback-only policy with cloud features disabled. A non-loopback socket attempt returned a permission error. We unloaded the model between briefs. The highest sample of the server and child processes’ combined resident memory was 5.73 GB, sampled about every 50 ms.

Use [MLX LM](../docs/mlx.md) for Apple silicon comparisons. The runner loaded a separate 4-bit Qwen3 checkpoint, disabled thinking and checked the returned text against the same permitted choices. Network access was denied to the process and its workers. Peak MLX allocations reached 4.96 GB. Process residency and allocator peaks measure different things. Both checkpoints carry Apache 2.0 terms. Each stays with the operator.

## Replay the checks

Run the [gateway examples](../score/gateway.md#check-your-machine) with fresh take names. For a cold comparison, unload only your own idle test model between briefs. Repeat immediately for a warm result. For the table, we timed selection, [the model lane](../score/local_ollama.py) and the [proposal check](../score/suggestion.py) using a monotonic clock. The CLI reports component timings and renders a separate WAV. The [MLX experiment](../docs/mlx.md) reports each pass as JSON.

[Gateway tests](../tests/test_gateway.py) substitute a local transport. They change a tag’s digest, advertise remote weights, withdraw a source, truncate a reply and stall the body. A failed request leaves the accepted track and its review queue intact. The saved Sparse preview used bar 89 and left the accepted revision at zero.

[Engineering evidence](engineering-evidence.md) · [Model setup](../score/gateway.md)
