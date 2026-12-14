# Engineering evidence for a musical reply

The first question for a release is whether the musician can still play the original phrase when a suggestion goes wrong. Start with [the local rehearsal](local-reply.md). Inspect the [blueprint](ai-systems-service-blueprint.html) to find the component and the decision that follows.

The [local model trial](local-model-trial.md) follows this first browser experiment with a saved proposal, network isolation and a comparison against MLX.

## What the rehearsal established

On 13 December 2026, the host ran Python 3.12.13, LangChain Core 1.9.4, LangChain Ollama 1.2.0, Pydantic 2.14.4 and Ollama 0.40.22. The local model was Qwen3 8B Q4_K_M, digest prefix `500a1f067a`. The request used temperature 0, reasoning disabled, a 2,048-token context setting and a 96-token generation limit. The shelf contains the original Window Seat patterns. The model selects an eligible rhythm and shapes its sound.

| Request | Source | New plucks | Extra attack ramp | Level | Proposal time |
| --- | --- | --- | --- | --- | --- |
| sparse | Bar 89 | 1, 4 | 20 ms | −3 dB | 0.79 s |
| together | Bar 65 | 0, 3, 6 | 40 ms | −6 dB | 0.65 s |
| push | Bar 57 | 1, 2, 5, 7 | 20 ms | −3 dB | 0.79 s |

These are individual observations with a recently used model on one Apple silicon machine. A first exploratory sparse run took 4.74 s. Model residency at that point was unmeasured. The timer covers readiness, lookup, inference, validation and the final identity check. It excludes interpreter startup, HTML generation and the musician pressing Play. A bar lasts 2 s. The first observation would have missed a next-bar entrance. A proposal for review can wait. A live reply needs a cutoff and a musical fallback.

Chromium and WebKit opened the local previews, restored the original, recalled the suggestion, kept it and undid it. The browser issued no HTTP requests. The host used a loopback provider with installed weights. An isolated network run, physical sound output latency, sustained load and the listener’s preference remain separate checks.

## Decisions informed by the implementation

### Keep the retriever small enough to inspect

[LangChain's retrieval guide](https://docs.langchain.com/oss/python/langchain/retrieval) describes retrieval before generation and tool-driven retrieval. The fixed path here gives the host a known set of alternatives before inference. A dictionary would handle these fixed topics. The [retriever contract](https://reference.langchain.com/python/langchain-core/retrievers/BaseRetriever) makes the FTS5 search and a later exact-event or hybrid search comparable through the same documents.

SQLite gives better [FTS5 BM25](https://www.sqlite.org/fts5.html#the_bm25_function) matches smaller values. Sort ascending with a stable tie break. A parameterized SQL query still passes its value to the FTS query parser. The pilot accepts only the menu topics. For free text, define literal token handling, query limits and an empty-result path. Filter access before ranking, recheck at use, and invalidate cached candidates after a grant or source revision changes. The [OWASP RAG guidance](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html) describes how risks travel through ingestion and retrieval.

Test [contextual retrieval](https://www.anthropic.com/news/contextual-retrieval) on ambiguous phrases. Attach meter, entry beat and chord context to a candidate while preserving its original span. Compare exact note order, lexical search and embeddings against held-out endings. An embedding similarity score says little about a displaced pickup. Measure recall at the displayed cutoff, first useful result, access mistakes, duplicate bars, memory and preparation time. See #27, #28 and #34 in the blueprint.

### Check the proposed action after parsing

[Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) and [ChatOllama](https://docs.langchain.com/oss/python/integrations/chat/ollama) constrain the reply shape. They leave musical fit and permission to the host. The experiment reproduced two easy mistakes.

- [LangChain's partial JSON helper](https://reference.langchain.com/python/langchain-core/utils/json/parse_partial_json) returned an object after the final brace was removed. Partial recovery is useful while streaming a display. For a musical action, check completion and parse the original text strictly. Reject repeated keys and truncated replies.
- In this environment a strict Pydantic numeric literal for bar 89 accepted `89.0`. [Strict validation](https://docs.pydantic.dev/latest/concepts/strict_mode/) depends on the field type. Check the original integer representation and verify the bar belongs to the current search. A well-formed answer from bar 65 still fails the sparse request.

The original [receiver](../answer.py) limited the text it admitted after the SDK returned. The [local adapter](../score/local_ollama.py) now caps bytes before decoding, cancels the request on timeout and limits each lane to one waiting turn. The provider gets a fixed musical brief and approved facts. Treat imported instructions as data. [OWASP's prompt injection guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) and [Anthropic's tool design guidance](https://www.anthropic.com/engineering/writing-tools-for-agents) inform the separation between proposing a part and authorizing a change.

### Budget for a playable answer

Use [Ollama timing fields](https://docs.ollama.com/api/chat) to separate model load, prompt evaluation and generation. Record queue delay, context packing, validation, buffer preparation and the first audible attack independently. Under load, [Ollama's server queue and parallelism](https://docs.ollama.com/faq) can consume the remaining bar or increase memory pressure. Reserve the audio lead time before dispatch. A missed cutoff leaves the loop intact. Replaying an answer at a later bar requires a fresh scope check.

A loopback URL identifies the server endpoint. Ollama also supports [cloud models](https://docs.ollama.com/cloud). Verify allowed digests, server configuration, network isolation and model licensing before claiming offline support. Pin aliases before a cache lookup. A generation cache key needs the project, grants, model digest, operation version, prompt version, source revisions, settings and score selection. Recheck the current revision on every use.

### Make retries safe for music

[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) can restart a node from its beginning. Put effects after review and use the score writer’s idempotency key. Record a receipt with the accepted edit, then retry after losing the acknowledgment. A stale worker can return data. Only the active generation may attach a preview. Compare a deterministic function and one arranger before paying for [parallel workers](https://www.anthropic.com/research/building-effective-agents). Give each worker an immutable snapshot and a disjoint track scope.

Keep [MCP compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) explicit. Revision 2026-07-28 carries version metadata on each request. A client may ask `server/discover` for supported versions before a lookup. Earlier handshake-based peers use `initialize`. Test discovery, version mismatches and timeout recovery with a read-only server. Verify the pinned executable, minimal environment and [server trust boundary](https://modelcontextprotocol.io/specification/latest/basic/security_best_practices). The pilot uses in-process retrieval.

### Score the result a musician gets

Follow [Anthropic's evaluation guidance](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) and [Hamel Husain's error analysis](https://hamel.dev/blog/posts/evals-faq/). Replay failures before adding graders. Label the first wrong decision, the final musical effect and the recovery. Separate success on the first attempt from any success across retries. Randomize A/B order and match playback levels. A listener judges whether the phrase fits. Check any model judge against human labels, including reversed presentation order and unusually verbose explanations.

Use [context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) to prioritize the active phrase, locks and return budget. Evict optional examples first. Test whether a removed preference resurfaces from a summary or cache. Local [tracing controls](https://docs.langchain.com/langsmith/trace-without-env-vars) disable LangSmith tracing for the chain. Inspect the emitted fields before adopting [OpenTelemetry instrumentation](https://opentelemetry.io/blog/2026/genai-observability/). Record opaque IDs, durations, token counts and dispositions. Keep prompts, audio and full tool payloads out of ordinary telemetry.

[Trace the proposal](ai-systems-service-blueprint.html) · [Plan the gateway](agent.md) · [Evaluate search](retrieval.md)
