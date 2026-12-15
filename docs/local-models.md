# Choose a local model

Open a terminal in your checkout and run the studio. The first run installs the optional Python packages. You choose which models to install.

```sh
uv run --locked --extra local python -m score.live
```

The command builds the players, starts the local web server and requests a browser tab. You can open the printed address while the terminal stays open. If another studio uses port 8765, append `--port 8766`. Use `--no-browser` to open the printed address yourself. After uv has cached the packages, add `--offline` after `run` to use that cache. Press Ctrl+C to stop the studio. [Set up Python and a runner](setup.md) for your operating system.

With Ollama selected, the launcher reuses the service on port 11434 or starts an installed copy with cloud access disabled. It keeps your model directory and stops its own child on exit. Check the settings of an existing service yourself. Use `--no-runner` to manage the process yourself. For other providers, start the runner you want before choosing **Find models**.

For the [Qwen3 8B reference](../score/gateway.md#check-your-machine), you can download the model once in a second terminal with `ollama pull qwen3:8b` while the service runs. You can also use an installed model or play with **Quick mix**.

## Hear a model before sending a brief

Free Play checks the selected runner’s model list when it opens. If the installed model matches the saved choice or the reference, **Describe the music** appears. The check uses the model list alone. You decide when to ask for music. **Quick mix** works on its own.

1. In **Free Play**, expand **Local AI studio**. Choose the runner and **Find models**. This reads the local catalog. The studio leaves downloads and server access settings to you.
2. Choose an installed chat model you trust. **Test and use** asks for a rising Glass answer to steps 1, 4 and 7. Python checks four decisions against the score. A valid answer saves the selection and the displayed time includes checking the model.
3. Press **Play test bar**. Gold marks your example call and mint marks the reply. The test plays one bar alongside the loop. **Stop** ends both. Your arrangement stays intact.
4. Enter your own brief. **Ask local AI** sends your words, palette, steps and permitted replies to the selected runner. **Quick mix** runs in your browser. You choose when to ask a model again.

A valid response can still sound wrong. Listen for a note in the gap you wanted. Try the same request twice to see whether the choice changes. A cold start may take longer. Duet and Voicing allow eight seconds. Free Play allows fifteen per model. A single short test measures that request alone.

## Start a runner you trust

Keep the inference service on `127.0.0.1`. Use a local model with at least 2,048 tokens of context. Disable remote forwarding and automatic downloads in the runner. A loopback address identifies the next hop. The studio cannot inspect the runner's own network activity. Keep credentials in the service that owns them. These adapters target locally managed servers that accept requests without authentication.

| Runner | Port | What to check |
| --- | --- | --- |
| [Ollama](https://docs.ollama.com/faq) | 11434 | [Start with cloud access disabled](setup.md#optional-local-arranger). Check `ollama list`. The studio checks the installed tag and full digest before and after a reply. |
| [LM Studio](https://lmstudio.ai/docs/developer/rest/list) | 1234 | Load a chat model and start the local server. The picker reads the native v1 catalog. Chat uses [structured output](https://lmstudio.ai/docs/developer/openai-compat/structured-output). |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) | 8080 | Run `llama-server -m MODEL.gguf --alias keys --host 127.0.0.1 --port 8080` with your own file. Give it a short alias. |
| [MLX LM](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/SERVER.md) | 8081 | On Apple silicon, use a local checkpoint and the example below. Port 8081 leaves 8080 available for llama.cpp. |
| [vLLM](https://docs.vllm.ai/en/latest/features/structured_outputs/) | 8000 | In your inference environment, run `vllm serve MODEL_DIRECTORY --served-model-name keys --host 127.0.0.1 --port 8000`. Use an installed checkpoint. |

For MLX LM 0.32.2, create the cache folder even when using a local directory. The model listing scans it. Replace the example directory with your installed checkpoint.

```sh
mkdir -p "$HOME/.cache/huggingface/hub"
HF_HUB_OFFLINE=1 mlx_lm.server --model ./MODEL_DIRECTORY --host 127.0.0.1 --port 8081
```

For a startup checkpoint listed by absolute path, select **default_model**. The adapter keeps the path off screen and out of preferences. MLX receives the schema in the prompt. The other compatible servers also receive the schema in `response_format`. Each server must return a matching model ID, completed answer and token counts. Chat templates and server versions vary. Check the result with **Test and use**.

**Identity.** Ollama reports a model digest. The other adapters fingerprint stable fields from the server listing and check them again after inference. Replacing weights behind identical metadata can escape that check. For a repeatable comparison, record the checkpoint revision and quantization separately and retest after changes.

**Memory.** Compact, Standard, Large and Studio allow reported model sizes up to 3, 6, 16 and 40 GiB. For Ollama the corresponding total resident limits are 4, 8, 24 and 48 GiB. The suggestion uses reported physical RAM where available and otherwise starts at Standard. The operating system and runner control real memory use. Some servers omit size. Check available memory before selecting a model or switching between two large ones.

## Compare and arrange

Test two models to compare their answers. Both receive the same brief, rhythm and palette. The studio asks each model in order. Each gets up to 15 seconds. Compare and Assign each part share a 30-second limit per request, even with five different models. If time runs out, the current take stays available. Try fewer models or ask again after they load.

- **Compare A and B** creates two takes. Select A, press Play, then switch to B. Restore returns to the arrangement you started with.
- **Quick reply + backing** lets you try the first model’s arpeggio and reply over your current backing while the second arranges chords, drums and bass.
- **Assign each part** sends one request per distinct model. Assign bass to one model and drums to another. Listen for the split between the two rhythms. The credits identify which choice each model supplied.

**Save setup for this sound** stores role IDs and the session mode for the current palette in this browser. **Recall setup** restores the assignments for review. A shared mix link carries musical settings. Requests, names and preferences stay on this computer.

## Reopen or reset

The last successful soundcheck supplies Free Play, Duet, Write a piece, Voicing, Listening and the local command-line routes. Reopen other tabs and restart separate studio processes after switching. A failed test keeps the previous choice. The studio retains the twelve most recent selections in `~/.code-to-score/models.json` under your home directory. To return to the Qwen3 8B reference, stop the server, move that file aside and start again. Clear browser site data to remove palette setups.

If the server is unavailable, choose **Use Quick mix**. A local failure leaves the current arrangement in place. The Cloudflare studio uses its own provider. [Check a failed request](../score/diagnostics.md) or [follow the command-line gateway](../score/gateway.md).
