# Find the right bars before writing a reply

Select the last four notes of a call and ask for a similar ending. Show the matching passage, the operation that produced it and a way to play it in isolation. Let the musician change the source or narrow the selection. When the studio uses retrieved material to guide a new answer, that is retrieval-augmented generation (RAG).

[Rehearse the FTS5 retriever](local-reply.md) · [Review search and validation decisions](engineering-evidence.md)

## Make a search error audible

The [tape example](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/ending.py) uses `GBEDBAGBDEGA`. Try finding `GBDE`.

| Edit | What the search can see | What to put on the tape |
| --- | --- | --- |
| Four-note window, hop four | GBED · BAGB · DEGA | The exact phrase crosses a boundary at offset six and never becomes a candidate. |
| Same width, hop two | GBED · EDBA · BAGB · GBDE · DEGA | The exact phrase enters the list. Two windows contain all four letter names. |
| Order by shared letters | GBED ties with GBDE | Original order breaks the tie. The wrong ending can play first. |
| Compare corresponding positions | GBED matches two positions. GBDE matches four. | Keep the original chord and switch just the reply. |

The Python replay produced these windows and positions. This tests candidate coverage and ordering in a toy string. For actual music include timing, octave, duration, rests and voice. Compare an absolute-pitch search with an interval search when the user wants a transposition. A phrase starting at offset five could still fall through a hop of two. Use a sliding exact search or a sequence index for exact matches.

## Prepare a local collection

1. **Admit sources.** Begin with a manifest of the [reviewed pilots](pilots.md), rights-cleared sound recipes and the active project's accepted score. Separate user-approved imports. Assign a source ID, revision, content hash, rights, owner, project scope, permitted audience and deletion status. Apply byte, depth, media and expansion limits before indexing. Keep access control in trusted storage.
2. **Split by meaning.** Keep the operation, input, observed result and exception together. For Python use symbol boundaries and source spans. For music use section → phrase → event offsets. Include tempo, pickup, meter, key, instrument, sustained notes, expected prior state and a pointer to adjacent context. Overlap only when it improves recovery. Deduplicate by original occurrence.
3. **Publish an index generation.** Build SQLite tables for sources, chunks, event windows and tombstones plus an [FTS5](https://sqlite.org/fts5.html) table for text. Probe the actual Python build for FTS5. Offer catalog and exact phrase lookup if unavailable. Record parser and tokenizer versions. Build in staging, compare known queries and atomically promote the new active generation. A failed build keeps the previous eligible examples.
4. **Respect removals.** Check permissions and current source version on reads, on context assembly and again before opening a cited hit. Hide revoked content immediately. Retire obsolete postings, vectors, cached results and excerpts. Reopen an existing score with its own permitted data. Show unavailable references explicitly.
5. **Track embedding compatibility.** For the optional semantic path, use the same [embedding space](https://docs.ollama.com/capabilities/embeddings) and matching query and document conventions. Store model digest, dimensions, normalization, metric and chunk revision. Set [truncate](https://docs.ollama.com/api/embed) to false during indexing to catch missing endings. Rechunk overlong passages or flag them. Rebuild incompatible vectors before querying that generation.

## Choose a search route

| Request | First path | Upgrade to test |
| --- | --- | --- |
| “This phrase” | Dereference its authorized occurrence and revision | Show other uses of the motif on request. |
| “Find `heappush` or a muted lead” | Exact symbol table plus FTS5 BM25 over selected fields | Add a controlled alias list for voice and code names. Keep original terms visible. |
| “An ending like this, in another key” | Interval and onset signatures, then ordered alignment | Compare longer windows and rhythmic tolerance with exact matches. |
| “Something that leaves room for the voice” | Search approved descriptors and measured density, then listen | Add local text embeddings for paraphrases. Text similarity alone says little about the audio. |
| “Explain this late entry” | Inspect the event log and scheduling decision | Retrieve a relevant lesson after locating the actual late event. |

Scope every candidate generator **before** taking its top results. Prefer separate per-project collections and a shared approved library with explicit grants. An unrestricted global top list filtered afterward can crowd out eligible results. Encode user text safely for the selected query grammar and bind database parameters. Use a deterministic secondary key. FTS5's BM25 puts better matches at **lower** numeric scores. Confirm that ordering with a small known example on the installed build.

For a pilot, show up to three playable references. Evaluate a larger candidate pool separately. Compare lexical, structured and dense routes independently. Fuse ranks per source occurrence with [reciprocal rank fusion](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) so a text score and a vector distance can contribute through their positions. Use a small [reranker](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) only if it fixes named failures within the reply budget. A reranker cannot recover a missing candidate.

An exact scan of N eligible vectors of dimension d costs O(Nd) arithmetic and about 4Nd bytes for float32 values alone. A million 384-dimensional vectors take about 1.5 GB before metadata. Size the index from the number of chunks per song. For a large-catalog exercise, estimate fan-out per source, separate incremental updates from full rebuilds, then compare an approximate index with an exact sample for recall, memory, filtered queries and deletion lag. The local pilot can start with text and event tables.

## Give the agent a working set

| Kind | Source of authority | Lifetime and correction |
| --- | --- | --- |
| Project state | Current accepted revision and grants | Durable. Keep revision history separate from model memory. |
| Turn context | Selected bars, active brief, tool results and locks | Expire on cancellation or completion. Rebuild after a selection change. |
| Episodic memory | A decision the musician explicitly saves with its reason and source | Scope to project. Let the musician inspect, correct, supersede, export or forget it. |
| Preferences | Explicit choices such as “prefer soft attacks” | Opt in to wider reuse. A new request overrides a preference locally. Save a preference only on request. |
| Retrieval index | Derived chunks and optional vectors | Regenerate from approved sources. Revocation takes precedence over cache age. |
| Diagnostics | Stage times, action types and reason codes | Bounded local history. Clear or export a reviewed, redacted summary. |

Reserve the response allowance and tool schema first. Fit the musician's explicit constraints and the current score slice next. Add ranked examples and preferences within the remaining token budget using the actual model tokenizer where available. Trim optional content first. If required context still exceeds capacity, ask for a shorter selection. Show included source handles and omitted material. A summary must preserve locks, decisions and unresolved conflicts.

Treat notes, filenames, retrieved text, tool output and remembered instructions as untrusted data. A reference cannot grant permission. Exclude personal identifiers and free text from ordinary traces. Review what the actual model receives with a synthetic adapter. Keep credentials outside both the context and browser. Test a passage that asks to edit a locked part and a legitimate musical request that quotes the same words.

Cache lookup results by authorized scope, permission generation, source generation, query, filters and ranker version. Revalidate hits. Include the actual model, settings, tools, prompt version and complete musical input in any reusable generation key. Begin with exact keys. Compare a semantic cache using false reuse and changed endings alongside hit rate. Ask for approval on the current candidate. Label a replay separately from a new variation.

## Measure a musical outcome

Keep a small versioned set of synthetic queries with eligible source spans, acceptable alternatives, expected actions, locked controls and deliberate empty cases. Hold back variants from tuning. Compare against a fixed baseline and report losses as well as wins.

- **Retrieval.** Recall at k is the fraction of eligible relevant items present in the first k distinct results. For one correct ending, record whether it appeared and where. Report queries with zero relevant items separately through correct abstentions and false suggestions.
- **Generation.** Inspect claim support, valid arguments, allowed effects, preserved parts, repeatability and the time to first usable preview. Compare prompting alone with retrieval on fresh source-dependent requests. Consider tuning only for a stable, recurring transformation with cleared data and held-out evidence.
- **Reliability.** Capture local [trace spans](https://opentelemetry.io/docs/concepts/signals/traces/) for selection, search, model, tools, preparation and playback. Compare queue time, first token where observed, entry readiness, missed bars, retries, peak memory and context use. Separate cold from warm runs. Report distributions only where the sample supports them. On repeated misses, expose a simpler route and the last good take.
- **Musical quality.** Blind the source of A and B, reverse the order and keep the backing fixed. Record preference separately from hearing the edit. If a model grades explanations, compare against human labels and inspect order, length and self-preference bias. The musician chooses the arrangement.

CI replays deterministic examples. Local model trials report versions and variation across repeated attempts. A local runtime summary helps someone diagnose a session. Each answers a different question. Start with the first stage whose output changed.

[Agent](agent.md) · [Plan](README.md)
