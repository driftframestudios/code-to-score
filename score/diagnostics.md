# Check a local arrangement request

Keep the current take playing. In a second tab, open `http://127.0.0.1:8765/diagnostics` while [the local studio](../README.md#run-the-studio-locally) is running with model support. Recorded-only mode serves the players and skips diagnostics. Use the port from your terminal if you chose a different one. Refresh to see what changed. The report reads the active lane’s counters without sending a generation request.

- `availability` shows whether the shared runner can take a request. `pending` includes the active request and any waiter.
- `last_outcome` and `last_ms` describe the last active turn and its duration in milliseconds, after queueing. An invalid browser request can leave both unchanged.
- `last_outcome` is `answered` after a successful arrangement and `reply` after a rejected model answer. `last_reason` gives the most recent active turn’s specific refusal when available. A success, cancellation or unrelated failure clears it. A request rejected before it enters the lane leaves the last active result intact.
- `attempts` counts turns across rooms. A two-part comparison can use two turns. Restarting the studio resets the counters. The report omits musical input, model output and scores.

For a question about a tool choice, use the [Window Seat rehearsal](../runbooks/trajectory.md) from the checkout. It shows the permitted source bars, selected bar and stop reason for a synthetic request. The local service counters describe actual turns. Keep the rehearsal and the service report separate.

## Count a failure once

The Window Seat audition in `answer.py` reports a stable category and reason. For example, `[reply.duplicate]` means the model returned the same key twice. An evaluation can count those failures even when the wording changes.

```python
from collections import Counter
from answer import ReplyError, Unavailable, suggest

failures = Counter()
for brief in ("sparse", "push", "together"):
    try:
        suggest(brief, local=False)
    except (ReplyError, Unavailable) as error:
        failures[error.code, error.reason] += 1
```

In [a notebook or async service](../planning/local-reply.md#use-a-notebook-or-async-service), import `asuggest` and use `await asuggest(brief, local=False)`. The recorded examples should all pass.

For one deliberate change, open `score/inference/replies.py` in a scratch copy. In the second call to `read_choices` change `true` to `1`. Predict the result, then run `uv run --locked python -B -m unittest discover -s tests -p test_suggestion.py -v`. The doctest expects `reply choice`. The integer now passes, so the failure line disappears. Restore the boolean and rerun.

| Category | Reasons | What to inspect |
| --- | --- | --- |
| `reply` | `incomplete`, `too_large`, `malformed`, `duplicate` | Completion, UTF-8 byte budget and JSON structure |
| `reply` | `bar`, `fields`, `choice`, `sound`, `source` | Whole bar numbers, expected fields, permitted values and returned matches |
| `stale` | `selection`, `rhythm` | Rebuild the selection and compare the rhythm with the current brief. |

The CLI, provider and HTTP checks stop at different points. An earlier provider refusal can carry just the category. The browser gets a category and retry interval. Use the local report for additional detail. Keep counts and synthetic case names separate from prompts and replies.

## Read the terminal diagnostics

Add `--diagnostic-log` to the studio, worker check, image builder, producer, phrase reader or MCP command you are already using. It writes local operator and worker events to stderr. The producer’s JSON, the MCP protocol and the image builder’s environment assignments keep their own output routes.

| Event | What to do with it |
| --- | --- |
| `startup` | Use the stage to distinguish dependencies, preferences, temporary workspace, build, generated players and the listening address. A ready server means you can open the page. |
| `runner` | A listener on the port means a process accepted a connection. Check what it offers with **Find models**, then test a reply. |
| `request` | Read the refusal code and retry interval. It can describe a request the active lane never admitted. `/diagnostics` still shows that lane’s latest turn. |
| `image` | Follow engine selection, preparation, build and image inspection. Use the last stage to decide where to look in the local build output. The image ID on stdout is ready to set for the worker check. |
| `reap` | `outcome=finished` confirms the reconciliation finished. Check the worker list again before restarting. `cleanup=review` means the engine or its lease check still needs attention. |
| `worker` | Read the worker role, last stage, outcome and cleanup separately. `stage=effective_policy` points to the check inside Linux. `outcome=returned` describes a completed exchange. Check the notes or model reply through its caller. `cleanup=removed` confirms removal, `not_needed` indicates the call ended before worker creation, and `review` requires the operator’s cleanup check. |

For example, run `uv run --locked python -m score.sandbox --diagnostic-log check mix` on the selected engine. If `stage=image_inspection` stops, confirm that the prepared image is present on that engine. An event’s elapsed time measures the reported operation. Worker time covers setup through cleanup. The model lane reports active-turn time. Follow [reply and downbeat timing](../EVALS.md#time-a-reply-and-its-downbeat) for when a validated reply reaches playback.

Share the execution mode, first blocked stage, code and cleanup outcome. Keep prompts, replies, mix links, host paths, engine addresses, headers and raw provider output local.

## Choose a recovery step

Use the [startup checks](../docs/setup.md#fix-local-startup) if the page or audio needs attention. For an empty model list or a stopped soundcheck, read the model picker’s status first, then [check the local runner](../docs/local-models.md#resolve-a-model-setup-problem). The request report above describes the studio’s active model.

The proposal endpoints return a short JSON code when a request fails. The studio keeps the earlier arrangement and waits for you to try again.

| Code | Next step |
| --- | --- |
| `input`, `size` | Check the selection or shorten the brief. The studio stopped before inference. |
| `access` | Open the exact loopback address printed at startup. |
| `cleanup` | Pause AI requests, [verify worker removal](../runbooks/isolation.md#recover-a-stopped-run) and restart the studio. Quick mix stays available. |
| `offline` | For a native service, check its loopback listener and catalog. For isolated Ollama, verify the engine and the prepared model image. |
| `deadline` | For a native service, check residency and allow it to load. For isolated Ollama, check the worker and cold-start budget. A new isolated exchange starts a fresh worker. |
| `exhausted` | A local operation tried to send an extra generation. Keep the current take. Check the route and SDK retry settings before a fresh request. |
| `busy`, `cooling` | Let the pending request finish or wait out the displayed interval. Use Quick mix while you wait. |
| `identity`, `capacity`, `auth` | Check the [approved model, resource limits and local setup](gateway.md). |
| `changed` | Reopen the room to use the new model selection. |
| `storage` | Check write access to your local preferences folder. |
| `stale` | Recheck the selection and its source permissions. |
| `reply` | The runner returned an unusable answer. Request another take or use a local rule. |
| `internal` | Check the studio setup. Save any edits you need before restarting. |

For example, `{"code":"offline","retry_after_ms":9500}` means wait at least 9.5 seconds before asking again. The HTTP `Retry-After` header rounds up to 10 seconds. The next request tests recovery. A zero wait means the response carries no timed pause. Follow the recovery action for its code.
The listening desk includes the allowed audio in the local player. At runtime Python renders the chosen takes again and sends their SHA-256 fingerprints with the musical evidence. The player checks each fingerprint against the original source, notes and role before switching the mix. A mismatched recording leaves the previous audio playing.
