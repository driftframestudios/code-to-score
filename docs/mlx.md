# Compare a local MLX reply on Apple silicon

Try the [recorded arranger](../score/orchestrator.md) first. The optional comparison asks Qwen3 for one glass rhythm on bars 9–10 of Window Seat. Each task runs once with a fresh model and again with the weights in memory. The score stays at revision zero.

## Prepare the model

Use a Mac with Metal and enough free memory for an 8B model. Run from the repository root. This separate environment needs Python 3.12 and about 120 MB of binary downloads on the tested Mac.

```sh
uv venv --python 3.12 rehearsals/mlx
uv pip install --python rehearsals/mlx/bin/python numpy==2.5.5 mlx==0.32.5 mlx-lm==0.32.2 transformers==5.27.1
```

Review the [Apache 2.0 checkpoint](https://huggingface.co/mlx-community/Qwen3-8B-4bit/tree/545dc4251c05440727734bcd94334791f6ab0192). Use the **4.62 GB MLX** version. Ollama uses a separate quantization and file format. Put these nine regular files in a dedicated directory outside the checkout. Set `weights` to its absolute path, for example `weights="$HOME/Models/Qwen3-8B-4bit"`. The runner checks each file against a combined SHA-256 digest and leaves the files on disk for later use.

- `model.safetensors`, `model.safetensors.index.json`, `config.json`
- `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`
- `added_tokens.json`, `merges.txt`, `vocab.json`

Disconnect the network. The first command verifies the snapshot, Metal and the local runtime. Add `--run` to load weights and make the requests. The runner uses [Hugging Face offline mode](https://huggingface.co/docs/huggingface_hub/en/package_reference/environment_variables#hfhuboffline), disables telemetry and requires local tokenizer files. The benchmark we ran also denied network access at the process boundary.

```sh
rehearsals/mlx/bin/python -m tools.compare_mlx "$weights"
rehearsals/mlx/bin/python -m tools.compare_mlx "$weights" --run
```

## What the first rehearsal showed

An Apple M4 Pro with 24 GiB of memory ran each task twice on macOS 26.7.3. The table reports time to a validated rhythm. The model chose the same source on both passes for each task.

| Task | Source | Fresh load | Resident | Peak MLX allocation |
| --- | --- | ---: | ---: | ---: |
| Sparse | 89 · reference | 2,700 ms | 509 ms | 4.96 GB |
| Together | 73 · alternate | 1,376 ms | 590 ms | 4.94 GB |
| Push | 49 · alternate | 1,176 ms | 591 ms | 4.94 GB |

All six proposals passed validation. Only the first sparse reply missed the two-second entry. Bar 49 ends on step 6. The requested pickup at step 7 comes from bar 57. To hear those two rhythms side by side, run `uv run --locked python -m score.compare push`. The listener decides which fits the song.

## Read the results

- **Candidate.** Each task uses the [selected context](../score/context.md) and the gateway's messages. The MLX chat template uses greedy decoding with thinking disabled. The host allows up to 2,048 tokens including 96 for the reply and checks a complete response of up to 256 bytes. [Compare the two rhythms](../score/compare.md) in both orders.
- **Clock.** The cold timer starts just before local model load. The warm timer starts with the same weights resident and a fresh prompt. The timer excludes Python startup and file verification. The operating system can cache file data across passes. The prefill estimate uses the provider's prompt tokens and throughput. First-token time starts at the beginning of the trial. Decode runs from that first segment through completion. The usable time includes validation. The parent gives each pass 45 seconds, including worker startup and verification on the first pass.
- **Entry.** A valid candidate must arrive before two seconds to make the hypothetical next bar. Preparing sound and delivering it to a speaker need additional time. The benchmark stops at a validated rhythm.
- **Memory.** `mlx_peak_bytes` is MLX's per-trial [peak allocation](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.get_peak_memory.html). The runner sets an 8 GiB evaluation guideline and a 256 MiB cache limit. Monitor system memory separately.

The runner prints summaries and leaves the session untouched. Keep local output under `rehearsals/` if you want to compare runs. [Runner](../tools/compare_mlx.py) · [Project map](../README.md)
