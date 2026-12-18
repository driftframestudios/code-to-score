# Choose a local model

Use the [recorded examples and local rules](setup.md#start-with-recorded-examples) while you set up a live model. The checkout installs the Python packages for talking to a runner. You choose the runner and its model files.

## Start with the Qwen reference

1. [Install and start Ollama in local-only mode](setup.md#optional-local-arranger). The studio finds Ollama on `127.0.0.1:11434`. An existing service keeps its own settings.
2. In a second terminal on the same computer, run `ollama list`. If you choose the reference model and it is missing, download it with `ollama pull qwen3:8b`. The [model listing](https://ollama.com/library/qwen3:8b) gives the download size. Check space for the files and available memory for playback and inference.
3. From the checkout root, run the command below. Open the printed address and follow the soundcheck in Free Play.

```sh
uv run --locked --extra local python -m score.live --no-browser --no-runner
```

To let the studio manage Ollama, run `uv run --locked --extra local python -m score.live` with Ollama as the selected runner. The launcher starts an installed Ollama with cloud features disabled, or reuses the process already listening on its port. Ctrl+C stops the studio and any runner it started. You can [start a different runner](#start-a-runner-you-trust) and choose it in the same picker.

Launcher-managed Ollama uses the account’s default model store and temporary settings. If you keep weights elsewhere, start your service with your chosen settings and use `--no-runner`. Both native paths use the operating system permissions of the service account.

For a separate CPU-only model worker, follow the [isolation runbook](../runbooks/isolation.md#isolate-ollama). Choose **Find models** explicitly. A soundcheck lasts for this session. Returning to recorded mode takes a restart with `--recorded-only`.

## Hear a model before sending a brief

In native mode, Free Play checks the selected runner’s model list when it opens. If the installed model matches the saved choice or the reference, **Describe the music** appears. This step confirms what the runner lists. Use **Test and use** to send the example phrase and check the reply. You decide when to ask for music. **Quick mix** works on its own.

1. In **Free Play**, expand **Local AI studio**. Choose the runner and **Find models**. This reads the local catalog. The studio leaves downloads and server access settings to you.
2. Choose an installed chat model you trust. **Test and use** asks for a rising Glass answer to steps 1, 4 and 7. Python checks four decisions against the score. A valid answer selects the model. A native test saves the selection on this computer. An isolated test keeps the choice for this session. The displayed time includes checking the reply.
3. Press **Play test bar**. Gold marks your example call and mint marks the reply. The test plays one bar alongside the loop. **Stop** ends both. Your arrangement stays intact.
4. Enter your own brief. **Ask local AI** sends your words, palette, steps and permitted replies to the selected runner. **Quick mix** runs in your browser. You choose when to ask a model again.

<details>
<summary>Recognize a successful Qwen soundcheck</summary>

![The Qwen soundcheck shows a saved model choice and the Play test bar button](qwen-soundcheck.png)

**Play test bar** appears after the studio validates the reply. This capture used an alternate test port. A standard Ollama setup uses port `11434`.

</details>

Listen for the first change you asked for, such as a note in the open gap. To compare variation, keep the brief and starting mix fixed. A cold start may take longer. Duet and Voicing allow eight seconds. Free Play allows fifteen per model. A single short test measures that request alone.

## Start a runner you trust

Keep the inference service on `127.0.0.1`. Use a local model with at least 2,048 tokens of context. Choose local-only settings in the runner and manage model downloads yourself. Loopback identifies the connection from the studio to the runner. The runner’s own settings govern any onward connections. Use a runner that accepts unauthenticated loopback requests. Keep credentials in the service that owns them.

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

**Save this sound’s setup in this browser** stores role IDs and the session mode for the current palette in this browser. **Open this sound’s saved setup** restores the assignments for review. A shared mix link carries musical settings. Requests, names and preferences stay on this computer.

## Resolve a model setup problem

Read the status in **Local AI studio** after **Find models** or **Test and use**. A listed model is a candidate to test. A passed test means the model returned a reply the studio can use. For a reply from the studio’s active model, use [the local request report](../score/diagnostics.md). It describes the latest turn admitted by that lane. Reading the report sends no inference request.

| What you see | What to try |
| --- | --- |
| The reference label appears and **Find models** lists nothing | Check the selected runner, its expected port and its model list. With Ollama, `ollama list` shows the files the running service knows about. The reference label describes the starting selection. |
| `offline` with a native runner | Check the [runner and its loopback port](setup.md#optional-local-arranger). Choose **Find models** once the service responds. |
| `offline` with an isolated worker | Check the local engine and the model image on that engine. Use the [worker policy check](../runbooks/isolation.md#isolate-ollama), then try discovery again. |
| `auth` | Use a runner that accepts unauthenticated loopback requests. For Ollama, [clear the API key in the studio shell](setup.md#start-the-studio-with-a-local-ollama-shell), then restart the studio. |
| `identity` or a stale selection | Compare the installed model with the approved digest. For a model update you choose to use, run **Find models → Test and use** again. Reopen the other studio tabs to pick up the saved choice. |
| `capacity` or `deadline` with a native runner | Use `ollama ps` for Ollama to see resident models. Check available memory and context, then let the approved model finish loading or select a smaller one. Retry with a fresh soundcheck. |
| `capacity` or `deadline` with an isolated worker | Check image fit, VM memory and the worker’s limits. Each exchange starts a new Ollama worker. Try a smaller approved model if cold loading exceeds the deadline. |
| `cleanup` | Use **Quick mix** and [confirm worker removal](../runbooks/isolation.md#recover-a-stopped-run) before you restart the studio. |
| `busy` or `cooling` | Let the active turn finish or cancel it. Respect the displayed retry interval. |
| `exhausted` | Keep the current take. Check which operation already sent a request before starting a new turn. [Request recovery](../score/diagnostics.md#choose-a-recovery-step). |
| The local model is unavailable and you want to keep working | Use **Quick mix** for browser rules or **AI Lab** to replay a recorded decision. |

## Reopen or reset

An isolated selection lasts until you stop the studio. Run a fresh soundcheck each time you start with `--isolated-model`.

For native services, the last successful soundcheck supplies Free Play, Duet, Write a piece, Voicing, Listening and the local command-line routes. Reopen other tabs and restart separate studio processes after switching. A failed test keeps the previous choice. The studio retains the twelve most recent selections in `~/.code-to-score/models.json` under your home directory. To return to the Qwen3 8B reference, stop the server, move that file aside and start again. Clear browser site data to remove palette setups.

If the server is unavailable, choose **Use Quick mix**. A local failure leaves the current arrangement in place. The Cloudflare studio uses its own provider. [Check a failed request](../score/diagnostics.md) or [follow the command-line gateway](../score/gateway.md).
