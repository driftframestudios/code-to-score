# Compare a local phrase server with direct lookup

Use [direct lookup](search.md) to find a phrase for an arrangement. Run this optional Model Context Protocol (MCP) experiment to hear what a second local client can retrieve from the same selection.

```sh
uv run --locked python -m score.stdio 89 --wav
uv run --locked python -m score.stdio 93 --wav
```

Open the printed files in `rehearsals/`. The louder notes in **listener-window-89.wav** start at 2.00 and 2.75 seconds. In **listener-window-93.wav** listen for one at 2.50 seconds. The quieter attacks on either side come from neighboring bars. The files play the source phrases. The selected glass part in bars 9–10 of Window Seat keeps its original eighths 1, 4 and 7. Omit `--wav` to compare in memory. Repeating an export replaces its file.

## What the client receives

The [host](stdio.py) opens the written score at revision zero and uses the [tool registry](tools.py) to read the selected plucks and look up sparse phrases. The [library](library.py) applies project permissions and checks the written source digest. The host gives the child a copy of this small view. The client can read one resource, `score://window-seat/9-10/plucks`, and call `find_phrase` with the integer bar 89 or 93.

The client checks the grants, project, library edition and score revision before sending and after receiving. A change ends the comparison. Start a new one with the current grants. The host verifies the returned ID, digest, notes and timing against its view, reopens the source by digest and renders both readings locally. Playback stays with the host.

## What the extra process costs

Both source WAVs matched the direct exports byte for byte. Reproduce the direct files with `uv run --locked python -m score.search window-89 --mode id --play 1` and the same command for `window-93`.

On one Apple silicon Mac with Python 3.12.13, the median read took about **0.2 ms directly** and **15 ms through a fresh server**. After one warmup, eleven paired trials read the selection and bar 89 in the same process. Both measurements included filtering. The server measurement also included launch, discovery, contract checks and shutdown. Both ended before audio rendering.

Keep direct calls in the studio. The separate client can read a host-approved phrase without opening the score database, at the cost of a second process and a protocol contract. This pilot uses public excerpts. The child runs with the operator’s OS privileges. Serving private projects would need a separate isolation and identity design.

## Review the protocol boundary

- The [worker](stdio_server.py) runs under the current Python interpreter in isolated mode with the standard library. The host checks the worker’s SHA-256 digest, stages those bytes in a temporary directory and passes the selection plus the Windows system root where needed. The worker has no model or network dependency.
- The client uses [MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) exclusively. Every request declares its version, client identity and capabilities. [Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) precedes the [resource](https://modelcontextprotocol.io/specification/2026-07-28/server/resources) and [tool](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) listings. The client treats an omitted `resultType` as `complete` and requires that value whenever the field appears. It compares the complete discovery and listing results with a reviewed digest before using either operation. A handshake-based peer needs a separate adapter.
- [Standard input and output](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) carry one UTF-8 JSON-RPC message per line. Limits are 4,096 bytes per line, eight calls including discovery, one outstanding request, two seconds per reply and eight seconds for the child session. On [cancellation](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation) the host sends the matching request ID and closes input. It gives the child 250 ms to exit before forced termination. If the session expires or the caller cancels during shutdown, the host finishes collecting the child’s exit status before it reports the interruption.
- To change either pin, review the worker and the exact discovery and listing objects first. `SERVER` hashes the script bytes with LF endings. `CONTRACT` hashes the sorted JSON from `encode` over the three complete results keyed by method name. The host uses those pins and its own grants to decide what the client can read.

Run `uv run --locked python -B -m unittest discover -s tests -p test_stdio.py -v` to replay source withdrawal, an incompatible version, a changed description and cancellation. In the [permitted example](stdio.py), try revoking bar 93 in a scratch copy. Predict which eighths remain before running the check. Restore bar 89 and repeat.

[Project map](../README.md) · [Listening and permissions](tools.md)
