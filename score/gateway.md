# Ask a local model for a take

Give the arranger two bars of Window Seat and audition the result as a separate WAV. Python keeps the guitar, chords and backing. The model chooses a glass rhythm from the permitted sources. You decide whether to keep it.

[Mac and Windows setup](../docs/setup.md) · [Recorded arranger](context.md) · [Ollama and MLX measurements](../planning/local-model-trial.md)

Use the [local picker](../docs/local-models.md) to save a runner for the whole studio. The commands below use that selection. On a fresh install the reference is Qwen3 8B on Ollama.

## Check your machine

Run from the checkout root. The first command checks the saved revision. The second uses the optional Python packages and synthetic replies. Run it once online to cache the packages. Both commands work without a model.

```sh
uv run --locked python -m score.session status
uv run --locked --extra local python -B -m unittest discover -s tests -p test_gateway.py
```

For the reference route, start [Ollama in local-only mode](../docs/setup.md#optional-local-arranger) on loopback. In another terminal run `ollama list`. The default is [Qwen3 8B](https://ollama.com/library/qwen3:8b) at the [reviewed digest](inference/models.py). If you choose to install it, `ollama pull qwen3:8b` downloads about 5.2 GB. Check the model license and available memory first. A tag can change. Use the full digest of the version you reviewed.

Disconnect from the network for an offline trial. The following commands use cached packages. **Ready** checks the installed model before loading weights. **Sparse** starts inference. Use a fresh name and the revision from status.

```sh
uv run --offline --locked --extra local python -m score.gateway ready
uv run --offline --locked --extra local python -m score.gateway sparse --name room --bar 9 --base 0
```

Open the printed file. Compare 16–20 seconds with the [original at that revision](session.md). Bar 89 leaves steps 1 and 4. Bar 93 puts one pluck on step 3. Try `together` for doubled guitar attacks or `push` for a pickup. To accept a proposal, follow [Keep a reviewed take](session.md#keep-a-reviewed-take) with its name and base.

Use Ctrl+C to stop a request. If setup or generation fails, the accepted take stays available. Use `uv run --locked python -m score.context sparse --base 0 --preview reference` for a recorded alternative with a new name. For gain and attack controls in a standalone HTML file, use the [browser audition](../planning/local-reply.md). Its edits stay in that tab.

## Keep playing during a local outage

The optional local servers for [Sketch](sketch.md), [Duet](duet.md) and [Voicing](voicing.md) each share one `ManagedLane` across requests. Two connection failures, temporary HTTP errors or active deadlines since the last valid reply open the circuit for ten seconds. During this pause the server returns HTTP 503 with the remaining whole seconds rounded up in `Retry-After`. Keep playing or choose a written example yourself.

After the pause, ask for another take. That turn alone tests recovery. A valid response from the pinned model closes the circuit. Another temporary failure starts a fresh pause. Cancellation, a changed grant or a malformed reply leaves the probe available to the next request. A readiness check alone cannot establish that the model can answer. The server sends each request once. The short-lived commands above start a new process each time.

### Check the handoff

Run the synthetic gateway tests above. In [the adapter](local_ollama.py), `_availability` shows how a runner can accept a probe at 22 seconds. In a scratch copy, change the second timestamp from `22` to `21.9`. Predict which attempt must wait. Restore the example and follow the [mock HTTP rehearsal](../tests/test_gateway.py) through an outage, a queued request and recovery.

Use `lane.stats()` inside the server process to read a fresh summary. Availability describes admission. The last outcome describes what the runner returned. Attempts start when the caller takes the slot. The last latency covers that turn in milliseconds after waiting. Cancelled waiters and rejected requests leave recovery to the active turn. Counters reset on restart. Prompts, replies and musical directions stay out of the summary.

## Choose another model

Read the installed tags from the local service. In a Mac terminal use `curl --noproxy '*' http://127.0.0.1:11434/api/tags`. In PowerShell use `(Invoke-RestMethod http://127.0.0.1:11434/api/tags).models | Format-List name,digest,size`. Compare that digest with a version you trust. Add both `--model NAME:TAG` and `--digest FULL_SHA256` to **each** gateway command. This Ollama override applies to that command. The studio keeps your saved preference.

Use an installed completion model that supports structured output and at least 2,048 tokens. A successful readiness check confirms the advertised details. A valid preview confirms the model can answer this request. Leave other model sessions idle. If a different model is resident, check `ollama ps` and let it finish.

## Follow the request

1. [Selection](context.py) packs the score and accessible examples. [The gateway](gateway.py) sends the brief, guitar, plucks, preference and permitted bar numbers with their steps. The same bar numbers constrain the response schema. The transport rechecks the selection and permissions just before sending the prompt.
2. The [local gateway](local_ollama.py) admits one active request and one cancellable waiter per model. [The adapters](inference/providers.py) check model identity before and after inference. The [memory profiles](../docs/local-models.md) bound reported sizes. The operating system controls peak memory.
3. The client uses loopback with proxy inheritance and redirects disabled. Ollama uses ChatOllama with tracing and caching off. Other runners receive direct local HTTP calls. The studio requests up to 96 output tokens within 2,048 total, limits chat bodies to 4 KiB out and 8 KiB in, and accepts one complete JSON object of up to 256 UTF-8 bytes.
4. [The coordinator](orchestrator.py) checks the source, project access and accepted revision again. It can ask for one replacement if a legal rhythm fails the score check. The 45-second turn covers waiting, generation, rendering and handoff. A late take stays out of the session.

The model runs in an operator-managed service. [Ollama’s local-only mode](https://docs.ollama.com/faq) governs that service. The `--offline` flag governs uv. [Review the controlled comparison](../planning/local-model-trial.md) for the network boundary we tested.
