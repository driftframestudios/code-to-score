# Audition a rhythm from another section

Ask for more room on bars 9–10 of Window Seat. The retriever finds phrases in the original score. A local model can choose one of them and shape its attack and level. You decide which plucks to keep.

[Explore the service blueprint](ai-systems-service-blueprint.html) · [Review the evidence](engineering-evidence.md) · [Play the original](../score/README.md)

## Hear the example first

Use [uv](https://docs.astral.sh/uv/) from the repository root. The script declares its own dependencies. The first run needs access to the packages and a Python 3.12 build with SQLite FTS5.

```sh
uv run answer.py sparse
```

Open the printed HTML address. **Example** uses a fixed choice from the retrieved results. Press **Play**, then **Undo**. The third pluck comes back. **Try again** restores the offer when the pair has no other draft and the accepted guitar and condition still match the request. **Keep** accepts the preview in this open page. The original song stays available separately.

## Ask the local model

[Check the model digest](../score/gateway.md) before the first call. This page produces an HTML audition. For an edit against the current saved revision, use the gateway command instead.

Use a shell with `OLLAMA_API_KEY` unset. The client automatically reads that variable. The command blocks authenticated sessions and redirects to keep this request on the configured local route.

Start a trusted [Ollama server](https://docs.ollama.com/faq) on loopback with cloud features disabled and the local `qwen3:8b` weights already installed. Set `OLLAMA_NO_CLOUD=1` on the server and restart it if needed. Check availability with `ollama list`. The script uses the existing service on port 11434. It leaves installation and model downloads to the musician.

```sh
uv run --offline answer.py sparse --local
uv run --offline answer.py together --local
uv run --offline answer.py push --local
```

The uv flag uses cached Python packages. The server controls its own connections. Use a disconnected host to establish end-to-end offline operation. Press Control-C to cancel the command. If a proposal is unavailable, play the example or the original track. A successful run replaces only the HTML preview for that brief and provider.

| Brief | Source bars the model can choose | Listen for |
| --- | --- | --- |
| sparse | 89 or 93 | Fewer attacks and room at the end of the bar. |
| together | 65 or 73 | Both voices on the guitar steps. Compare the second condition with `elif`. |
| push | 49 or 57 | A pickup over the two-step pattern. |

The source label names the rhythm. The target chords still supply the pitches. An agent works from the written arrangement. Changes in an open browser stay in that page. Reloading a proposal starts a new audition.

## Use a notebook or async service

Use Python 3.12 with the `local` extra. Run this cell from the repository root to check the recorded choice on the notebook’s event loop.

```python
from answer import asuggest

take = await asuggest("sparse", local=False)
print(take["source"], take["slots"])  # 89 (1, 4)
```

For a live request, [check the local model](#ask-the-local-model), then use `await asuggest("sparse", local=True)`. To check just the model identity, import `aidentity` from `answer` and use `await aidentity()`. Synchronous scripts can keep using `suggest` and `identity`.

## Follow the request

1. [Phrases](../answer.py) uses SQLite FTS5 to rank six approved bars for three topics. The first lookup collects the top two rows per topic before closing the database. Later lookups in the same process reuse those rows until the source list, tags or topics change. Each caller gets fresh LangChain documents with plucks from [the score](../score/window_seat.py). The [project search](../score/search.py) ranks the phrases each project can currently use.
2. A LangChain runnable passes only those matches and the selected brief to a chat prompt. The example uses a recorded choice. The local path uses ChatOllama with a JSON schema. The model can choose a bar, gain and attack ramp. The host owns the destination, original score, instrument and output path.
3. The receiver checks the finish reason and original JSON, validates types, ranges and membership, and verifies the selected rhythm against the score. The installed model digest must agree before and after the call. The command discards a result arriving after its 45-second review window. The HTTP timeout applies to network operations. Use the separate [recorded arranger](../score/orchestrator.md) to rehearse cancellation across workers.
4. [The instrument](../score/web/studio.js) installs the validated data as a draft. The player reads the same Python outcomes as a hand edit. Changing the second condition or deleting a step remains a musical choice. The browser has no model connection.

## Check the receiver

```sh
uv run --locked --extra local python -B -m unittest discover -s tests -p test_reply.py -v
```

The [reply checks](../tests/test_reply.py) use synthetic data. In the `Phrases` docstring, change the first query from `push` to `sparse`. Both return two bars. The changed query returns 89 and 93 instead of 57 and 49. Restore `push` and run the checks again.

Try a valid bar from a different search and an incomplete response. Both should stop before playback. Compare a local proposal separately. A successful model call establishes a candidate. Listen to the end of the phrase before deciding whether it leaves enough room.

[Agent architecture](agent.md) · [Studio plan](README.md)
