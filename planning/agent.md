# Play with a local agent

A musician selects two bars of guitar and the empty region that follows. They ask for a short reply, one octave lower, with the bass and drums locked. The studio shows the target, the retrieved example and the proposed notes. They can shorten the answer, play it, keep it or return to their original loop.

[Try the LangChain pilot](local-reply.md) · [Open the service blueprint](ai-systems-service-blueprint.html) · [See the evidence](engineering-evidence.md)

The optional LangChain command can already select a rhythm with an installed model. Replay a fixed suggestion in tests. The [local gateway experiment](https://github.com/driftframestudios/code-to-score/issues/26) also requires an actual offline run with installed weights. The film demonstrations supply examples of timing and review. Measure inference separately on the receiving machine.

## Compare answers to the same guitar

[Two arrangers](../score/ensemble.md) retrieve separate examples for a sparse answer and a pickup. They share one accepted version and one inference budget. The reviewer can stage one proposal after hearing both. Changing the score during review invalidates that comparison.

## Propose an edit from a picture

In the [planned visual studio](visual-instruments.md#free-play-with-a-local-agent), a musician selects a note, cable or search window. The local agent can show another view of that selection or propose a Python operation. Keep the selection and playing bar intact while the musician compares the two versions.

## Follow one request

```mermaid
flowchart TD
    UI[Selection and musical brief] --> O[Orchestrator]
    O --> R[Scoped retrieval worker]
    R --> C[Context builder]
    O --> C
    C --> G[Model gateway]
    G --> L[Local inference]
    L --> V[Proposal validation]
    O --> V
    V --> T[Tool registry and permission checks]
    T --> P[Score compiler and preview worker]
    P --> A[Audition lane]
    A --> E{Editor keeps it?}
    E -->|Keep| S[Revision check and score transaction]
    E -->|Discard| D[Release preview]
    S --> B[Prepare next playable window]
    B --> M[Audio transport]
    T -. optional lookup .-> X[Reviewed MCP server]
```

Use one local application with modules and a small worker pool. The diagram shows responsibilities. The model process and any external tool server have separate lifetimes. A project can play and accept hand edits before the inference process starts.

| Owner | Input and return | Decision it owns |
| --- | --- | --- |
| Local session | Authenticated local connection, project, role, current grants and selection | Issue scoped handles. Refresh grants on use. An operation name or model response carries no authority. |
| Orchestrator | Request ID, base revision, generation, requested effect, limits and deadline → a terminal result | Admit, route, cancel, retry, collect, preview or stop. Own the status the musician sees. |
| Retrieval worker | Eligible collection and musical query → versioned passages with spans | [Find candidates](retrieval.md) before constructing the prompt. A direct user-selected phrase can bypass search. |
| Context builder | Active score slice, locks, typed tools, remembered preferences and ranked evidence → bounded context | Reserve output room, identify sources, omit stale data and report any loss of optional context. |
| LLM gateway | Role alias, pinned provider configuration and result schema → a candidate or a typed failure | Select the local model, limit resource use and measure inference. Resolve aliases to concrete versions before lookup or caching. |
| Tool registry | Operation, version and arguments → a validated value under current grants | Own the allowed effects, bounds, input and output types, implementation and cancellation policy. |
| Workers | Immutable input, budget and cancellation handle → data with request and revision IDs | Search, check range, arrange or render. A worker hands back results. Only the session's score writer commits. |
| Score writer | Reviewed preview digest, authenticated editor action, expected revision and command ID → accepted revision | Commit once, reject conflicting reuse and report stale work. Undo creates a new revision. |
| Transport | Accepted windows and optional temporary audition → scheduled sound | Keep time even if inference, retrieval, UI drawing or tracing stops. |
| Local trace | Sanitized stage events → an inspectable path to the note | Explain what ran, what was skipped and what reached the listener. Keep preferences, private text and run diagnostics separate. |

## Choose the smallest route that can play the request

- **Move this note one octave down.** A direct edit calls the transpose operation. The musician sees the changed pitches immediately.
- **Give this phrase a quieter answer.** Ask the local model for a bounded proposal using the selected phrase. Let the musician specify whether “quieter” means softer attacks, fewer events or a darker instrument.
- **Use the feel of this other tape.** Retrieve a permitted passage, show the match and pass its rhythmic features to the arranger. Report the source and the generated changes separately.
- **Write a song.** Request the form first, with lengths, meter, key, motif roles and a return. Expand sections from trusted recipes in a fixed order. Validate outstanding ties, transitions and register conflicts before offering stems. Preview an excerpt while the remaining sections prepare. A rejected ending can be replaced independently.
- **Explain this entrance.** Read the actual event and its source map. Use a model for optional explanation. Include the exact operation and evidence even if the model is unavailable.

### A proposal the musician can inspect

The host creates the request and binds it to project, revision, selection, tool version, permitted lanes and expiry. The model returns only proposed musical content. Here the host has offered opaque handles for the selected call and a blank answer lane.

```json
{
  "operation": "answer",
  "source": "call-A",
  "target": "reply-B",
  "start_bar": 9,
  "bars": 2,
  "transform": {"semitones": -12, "rhythm": "leave_last_beat_free"}
}
```

Version the operation schema. Reject unknown fields, out-of-scope references, ambiguous units, impossible pitches, non-finite values and expansion over budget. Limit bytes and nesting before expensive work. Define the bar range as 9 inclusive through 11 exclusive. Check notes sustaining into locked space as well as starts. Inspect the resulting event diff against permitted tracks. Show “Answer enters at bar 9, one octave lower. Drums and bass stay as recorded.”

Bind approval to the exact candidate, base revision and scope. In one SQLite transaction, look up the scoped command ID and payload digest first, check the expected revision for new commands, then persist accepted state and result together. A lost acknowledgement replays the prior result after authorization. A different payload needs a new decision. Reopening a project reconstructs the score. Audio playback remains a separate, recoverable action.

## Give every turn an end

Start with a fixed workflow. Use a bounded tool loop only when an intermediate result changes the next action. Compare [workflows and agents](https://www.anthropic.com/engineering/building-effective-agents) against the recorded fixture. A small state machine should be enough to begin.

| At this point | Continue when | Otherwise |
| --- | --- | --- |
| Selection | Project, source, target and grants agree | Retain the selection and request the missing musical choice. |
| Retrieval | Evidence is current and covers the request | Show an empty result. Offer a new variation using the selected phrase alone. |
| Generation | Complete candidate arrives with validation time left | Release the slot. Keep playing. Offer a fresh later entry. |
| Validation | Operation, ranges, locks and output all pass | Show the failing field. Allow one bounded repair if budget remains. |
| Preview | Turn, generation, revision and grants are still current | Drop a detached result. Keep a recoverable draft only for its original owner. |
| Keep | Editor confirms the current preview | On conflict, compare the newer take. Offer to replay the proposed change on a new copy. |

Trial limits per short turn are one active generation per model, one queued replacement per lane, two read calls and one repair inside a single wall-clock budget. Stop on cancellation, no progress, repeated normalized tool arguments with the same state, budget exhaustion or a newer request. A form-generation job gets its own cancellable background budget. Release worker slots, subprocesses and buffers even after partial startup. A timeout ends the turn. Check whether work actually stopped before reassigning capacity.

## Trade phrases and overlap them

For **Call and response**, tap the pads or select a phrase. Keep the original onset offsets and offer a quantized copy. Reserve a gap for the reply. For **Duet**, give the second part its own register, allowed overlaps and rests. Show where a sustained note would cross a boundary.

At 120 quarter notes per minute in 4/4, two bars provide four seconds. If the call finishes at the start of bar 7 and the reply enters at bar 9, a trial 500 ms scheduling margin leaves 3.5 seconds for lookup, generation, checks and preparation combined. Measure the margin on the receiving device. An immediate answer after a full call requires advance preparation, a local rule such as echo, or a later entry. Show the next available entry in the transport.

Default to manual audition. A musician can explicitly enable a temporary reply lane for a particular range and turn count with volume, stop and mute controls. Recheck the key, revision, deadline and permission before entry. A timely reply may play on that lane. Only **Keep** changes the project. When a response misses the bar, leave space or use a fallback the musician chose. Rehearse it later on request.

## Start one model locally

Use an installed Ollama model with [structured output](https://docs.ollama.com/capabilities/structured-outputs) and a separate validation pass. Send one complete response for the first release. Restrict the destination to the approved local endpoint, enable [local-only mode](https://docs.ollama.com/faq), verify the model is resident locally and repeat disconnected. Make model installation, size and license a visible setup choice. Preserve the identity of the actual weights, quantization, prompt template, runtime, schema and decoding settings in local diagnostics.

Measure cold load separately from prompt processing and generation. Use [provider timing fields](https://docs.ollama.com/api/chat) alongside client elapsed time. Measure first-token latency only in a streaming experiment. Preview time includes validation and preparation. Compare [MLX LM](https://github.com/ml-explore/mlx-lm) on Apple silicon with equivalent tasks and record differences in model or quantization. Pick the smallest model that meets the musical and timing criteria on the target machine. Keep a manual editor, deterministic transforms and a plainly labeled recorded demo available separately.

Begin with one admission queue. Prioritize a near-term reply over background arrangement work before dispatch. Rate limits bound arrivals, concurrency limits bound work in flight and deadlines expire old requests. At ten times the offered load, inspect queue age, memory pressure and missed entries. Add load balancing only for measured contention across compatible installed replicas. Count retries against the original budget. Make any cheaper-model fallback explicit and opt-in.

## Keep tools small

| Tool family | Effect | Example limit |
| --- | --- | --- |
| `read_selection`, `find_phrase` | Read authorized material | Selected range or permitted result window |
| `answer`, `transpose`, `arrange` | Propose score data | Named tracks, bounded duration, voices and expansion |
| `preview` | Allocate temporary audio | Current generation only, expiring handle and bounded buffer |
| Keep, export, publish, run Python, install | Separate human actions | Absent from the model tool list |

A model-generated operation crosses the same schema, permission and musical checks as a visual edit. Treat every tool description, document and result as data. Validate the observed effect, including edits to shared definitions that would also affect a locked part.

### When a second client wants a server

For a second client, [share a Free Play mix or a saved passage](../score/stdio.md). The client can return a different arrangement as a local music link. A separate launch for Window Seat can produce one named WAV for review. Keep playback on the musician’s clock. The editor accepts a take in the session.

In the [original MCP experiment](https://github.com/driftframestudios/code-to-score/issues/35) the local agent host owns a client connection to a reviewed score server. Offer a selected-phrase resource and a lookup tool over [stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio). A later lesson server could expose reviewed examples separately. Give each server only a scoped data view, fixed executable, minimal environment and a bounded lifetime. Preserve stdout for protocol messages.

Pin a mutually supported [protocol revision](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) and SDK. For the 2026-07-28 protocol, probe `server/discover` before use and declare the version on requests. Earlier session-based clients use a different handshake. Refuse an unsupported pairing with a clear setup action. Compare tool definitions with the reviewed allowlist, validate [inputs and results](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), recheck grants on every call and pause changed contracts. A tool server is a separate process with its own privileges. Review isolation and shutdown as part of installation.

## Compare workers and inspect the result

A retrieval worker and a render worker can be ordinary functions. For a [parallel arrangement](https://github.com/driftframestudios/code-to-score/issues/36), compare a single model with a coordinator delegating harmony and percussion. Give each a snapshot and disjoint lane grants. Join in track order, expose overlapping edits and cancel dependent work when a required input fails. A logical split can run serially on a small machine. Keep the separate roles only if listening or reliability improves within the same total budget.

[Explain a turn](retrieval.md#measure-a-musical-outcome) · [Studio](studio.md) · [Plan](README.md)
