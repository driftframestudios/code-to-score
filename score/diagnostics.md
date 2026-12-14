# Check a local arrangement request

Keep the current take playing. In a second tab, open `http://127.0.0.1:8765/diagnostics` while [the local studio](../README.md) is running. Refresh to see what changed. Reading this report leaves the model idle.

- `availability` shows whether the shared runner can take a request. `pending` includes the active request and any waiter.
- `last_outcome` and `last_ms` describe the last active turn and its duration in milliseconds, after queueing. An invalid browser request can leave both unchanged.
- `attempts` counts turns across rooms. A two-part comparison can use two turns. Restarting the studio resets the counters. The report omits musical input, model output and scores.

## Choose a recovery step

The proposal endpoints return a short JSON code when a request fails. The studio keeps the earlier arrangement and waits for you to try again.

| Code | Next step |
| --- | --- |
| `input`, `size` | Check the selection or shorten the brief. The studio stopped before inference. |
| `access` | Open the exact loopback address printed at startup. |
| `offline`, `deadline` | Check that the selected runner is running and allow the model time to load. |
| `busy`, `cooling` | Finish a pending request or wait for the pause to end. |
| `identity`, `capacity`, `auth` | Check the [approved model, resource limits and local setup](gateway.md). |
| `changed` | Reopen the room to use the new model selection. |
| `storage` | Check write access to your local preferences folder. |
| `stale` | Recheck the selection and its source permissions. |
| `reply` | The runner returned an unusable answer. Request another take or use a local rule. |
| `internal` | Check the studio setup. Save any edits you need before restarting. |

For example, `{"code":"offline","retry_after_ms":9500}` means wait at least 9.5 seconds before asking again. The HTTP `Retry-After` header rounds up to 10 seconds. The next request tests recovery. A zero wait means the studio has imposed no pause.
The listening desk includes the allowed audio in the local player. At runtime Python renders the chosen takes again and sends their SHA-256 fingerprints with the musical evidence. The player checks each fingerprint against the original source, notes and role before switching the mix. A mismatched recording leaves the previous audio playing.
