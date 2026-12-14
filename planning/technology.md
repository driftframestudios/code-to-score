# Choose the local stack by rehearsing one edit

Use **Python for the score and local agent, TypeScript with native ES modules for the first interface, Web Audio for playback and SQLite for projects and retrieval**. Start with a local browser and one Python application. Keep the reviewed offline renderer for film exports and timing comparisons. These are proposed choices. The [first instrument](../score/README.md) ships as a standalone page with native JavaScript checked by TypeScript. The service and project store are future work.

The [LangChain rehearsal](local-reply.md) runs as an optional local command. The browser plays the resulting proposal independently. See [what the trial established](engineering-evidence.md).

## A thin path from a checkout to a song

1. Reproduce the [reference film](https://github.com/driftframestudios/code-to-score/issues/3) in its pinned Python 3.12 environment using uv. Start with a standard-library event trace, then the original NumPy synthesis, Pillow or Skia drawings and PyAV exports. Validate dependencies on each supported platform. Keep the film environment reproducible if the player adopts a newer interpreter.
2. For the first [browser experiment](https://github.com/driftframestudios/code-to-score/issues/19), prepare a small song and timed events in Python. Let a browser play, seek and return to one edited bar. Use [Vite](https://vite.dev/guide/) to develop and build static files. Type-check separately. Keep themes in CSS custom properties and source maps in the development build. Lock the toolchain and check its current builder before using plugin-specific options.
3. Serve the built files and typed requests from the same loopback origin through [FastAPI](https://fastapi.tiangolo.com/tutorial/static-files/) and an ASGI server such as Uvicorn. Keep rendering off the event loop. Start with local HTTP for score, commands and preview data. Add a versioned event stream only for progress that needs it. On reconnect, request the current snapshot and discard stale messages. WebSocket delivery time is independent of musical time.
4. Store accepted revisions, operation IDs, scoped preferences and source metadata in [SQLite](https://docs.python.org/3.12/library/sqlite3.html). Use explicit transaction handling and a single writer. Keep per-user projects, indexes and caches outside the checkout. A portable project uses an explicit schema version, relative asset identifiers, digests and rights. Preview an import and preserve the old version before migration.
5. Offer installation of the [local model](agent.md) as a separate step. Verify an offline generation on a prepared device. Provide ordinary composition and playback if the musician skips it. Use LangChain for phrase retrieval, prompting and the local model adapter. Keep musical rules and playback independent of the adapter. Compare a Python coordinator with a durable workflow engine when a musician needs to resume a turn after interruption.

Serve a built local application to the musician. Node and the development server can remain contributor tools. Measure startup before deciding whether to bundle a desktop application.

## Front-end contenders

| Approach | What it buys | What would justify choosing it |
| --- | --- | --- |
| **Native modules + strict TypeScript** | Mount existing controls through small typed adapters. Keep the DOM for labels, exact fields and focus. SVG works well for selectable marks. Use canvas for dense drawings with an equivalent event list. | First choice if ownership and disposal stay clear as the rack changes. Check direct imports, CSS isolation and keyboard return. |
| **React + TypeScript** | A declarative shell for multiple inspectors, history and shared selection. A ref owns the empty host for a native instrument. Use [useSyncExternalStore](https://react.dev/reference/react/useSyncExternalStore) with stable immutable snapshots. | Choose if independent views repeatedly drift out of sync or require duplicate reconciliation. Exercise mount, cleanup and remount under [Strict Mode](https://react.dev/reference/react/StrictMode). Keep the transport and frame loop outside component renders. |
| **Web Components** | A stable element boundary if the same instrument needs multiple hosts. | Try once two hosts need it. Verify focus, accessible names, event composition, form behavior and style tokens across the boundary. |
| **Python desktop interface** | A single authoring language for a small playback, analysis or REPL utility. | Compare it if browser integration becomes a setup obstacle. Rebuilding the rack, touch behavior and responsive drawings would add maintenance. |
| **Rust with a desktop webview** | A [Tauri shell](https://tauri.app/concept/architecture/) can retain the web interface while offering native file and device integration. | Evaluate once installation, signed distribution or device permissions justify another runtime. Measure the cost of distributing Python and model adapters alongside it. |

### Test React fairly

Use the **same** selection, reel, CSS and recorded late reply in both hosts. Switch a preset, type an exact value, move to a second track, unmount the first and release the old reply. Remount and play. Compare lost focus, stale writes, duplicate subscriptions, setup complexity, bundle cost, long tasks and broken attacks on a representative laptop. Repeat from built files. A development hot reload must dispose observers and audio resources or reload the page with the draft recoverable.

### Other language roles

- **Java** earns an early comparison as a second lesson language in [#13](https://github.com/driftframestudios/code-to-score/issues/13). Compare Python `deque.popleft()` on empty input with [ArrayDeque](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/ArrayDeque.html) `removeFirst()` and `pollFirst()`. Keep explicit rest semantics. Share the event fixture across languages. A JVM service becomes relevant when a contributor needs an existing JVM integration.
- **Go** could host a separate worker service if scheduling, cancellation and distribution become independent operational problems. Compare [pipelines and cancellation](https://go.dev/blog/pipelines) with the Python worker on the same stalled consumer. A service adds serialization, process management and recovery paths.
- **Rust** could own a measured hot path such as a DSP kernel, sample conversion or a bounded device callback. Compare against NumPy or Web Audio on the same samples first. Include copy cost, audio underruns, build availability and numerical tolerances. Check deadlines on the target device.
- **JavaScript audio processing** through AudioWorklet is the next browser option after scheduled buffers. Try it for live modulation or low-latency input. Keep model calls, storage and allocation-heavy work away from the rendering thread.
- **Playwright and FFmpeg** support review and export. Drive an offline scene from score time and decode the result. Reserve wall-clock capture for an improvised performance.

## Protect a local session

Bind to loopback, serve only the built asset directory and validate the host and requesting origin. Establish a short-lived local session with a per-launch secret delivered outside public URLs and logs. Require a session-bound anti-forgery check on edits. Use same-origin requests, scoped project handles and explicit file selection. Apply the same policy to a streaming connection. [OWASP's request-forgery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) informs the browser boundary.

Allow the backend to select only configured local inference endpoints. Keep secrets and local paths out of browser bundles. Treat imported scores as data. Check size before decode, then schema, ranges and expanded cost. Review rights before copying examples, distributing models or publishing a take. Shared hosting would require a separate design for identity, isolation, deletion, quotas and operations.

## Decide with a small set of measurements

Run the same saved edit cold and warm. Record device class, versions, cache state, first playable bar, edit-to-preview delay, peak memory, missed audio entries and whether the draft survived a restart. Compare the plain take and the full track. Set budgets after observing this baseline. Keep decoded timing, browser behavior and listener preference as separate evidence.

- **Every relevant change** runs its smallest deterministic check. A stable Python example can carry a doctest. For a transport change inspect the first affected attack, a neighbor and recovery.
- **Interface changes** replay one combined rack journey in Chromium and WebKit, including a narrow view, keyboard operation and a pending edit. Physical device timing still needs a device.
- **Model changes** replay sanitized fixtures first. Compare installed models locally only when the result could alter a decision. Keep weights, prompts, traces and generated media out of ordinary CI.

[Control reuse](studio.md) · [Playback](score.md) · [Plan](README.md)
