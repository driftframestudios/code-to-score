# Can the answer reach the next beat?

Play [First note in](../score/stream.md) with **One slot left**, then **Miss the beat**. At 3,400 ms a complete note has exactly 100 ms to reach the final slot. At 3,401 ms the listener hears the backing alone at that slot. A fast first token can still lead to a missed note.

Use this comparison to decide where to spend engineering time. Keep playback on the device. Let a local model propose a phrase under a deadline, with a deterministic choice ready for the next bar. Add serving infrastructure when a replay of the intended workload exposes a specific constraint.

## Follow a request into the player

1. **Freeze the request.** Capture the project, score revision, allowed operation, pulse, source versions, model identity, deadline and cancellation handle. Recheck eligibility at dispatch and when using the result. [Hold the common tones](../score/voicing.md) lets a listener remove an example while the arranger thinks.
2. **Find the evidence.** Restrict the candidate set before scoring. Preserve event order, exact bar IDs and chord positions alongside text. Resolve a proposed ID against the current library. The player owns the actual score data.
3. **Schedule work.** Admit bounded requests and keep estimates of queue wait separate from generation time. Compare fair turns with deadline order using the same arrivals in [Interlock](../score/interlock.md). Test starvation by looking at each line’s longest gap.
4. **Receive events.** Buffer bounded bytes, frame complete events, validate revision, sequence and permitted values, then reserve a slot. An identical retry can reuse the first result. A conflicting retry invalidates the phrase. [LangChain stream modes](https://docs.langchain.com/oss/python/langchain/streaming) expose different units, including model chunks and application updates. Only the host can turn a complete, checked event into a preview.
5. **Commit once.** Keep the draft apart from the backing. Cancel queued notes with their preview, let the backing finish and reject a stale reply. The musician chooses whether to keep one complete edit. The [gateway](../score/gateway.py) currently validates a complete proposal. The streaming player uses authored input timings and local playback.

## Find a phrase across a bar line

The studio’s twelve-note ending includes G B D E at positions 6–9, across a bar line. I replayed the existing [ordered search cases](../score/ranking.py) with four-note windows. Only the distance between starts changed.

| Stride in notes | Indexed spans | G B D E and its transposition | G B E D | B E D B |
| --- | ---: | --- | --- | --- |
| 4 | 3 | Missed both | 0–3 | Missed |
| 2 | 5 | 6–9 | 0–3 | Missed |
| 1 | 9 | 6–9 | 0–3 | 1–4 |

All three rejected B D E B. These are exact span checks on one known ending. They measure which answers a retriever could return before ranking. A reranker cannot recover an absent candidate.

Run this in a Python shell at the project root. The result IDs use an exclusive end position.

```python
from score.ranking import CASES, Library, examples, passages, structured

with Library() as library:
    library.rebuild(examples())
    ending = next(p for p in library.eligible("studio") if p.id == "ending")
    rows = dict(passages([ending], False))
    for stride in (4, 2, 1):
        spans = {k: v for i, (k, v) in enumerate(rows.items()) if i % stride == 0}
        found = {}
        for name in ("boundary", "permutation", "repeats", "new-key", "absent-order"):
            query, expected = CASES[name]
            found[name] = tuple(structured(spans, query))
        print(stride, len(spans), found)
```

Use sliding windows for short note queries. For a song, retain the original event IDs, offsets, tempo map, track and pickup in a parent phrase. Index a smaller child and expand to its parent only within the current grant. Deduplicate by source revision and event span before rank fusion. With length `n`, width `w` and stride `s`, the number of complete windows is `max(0, 1 + (n - w) // s)`. Storing offsets costs one pair per window. Copying each span also costs up to `w` items per window.

For code, start with function boundaries and include the owning type or caller when the name is ambiguous. For prose, use section headings and paragraph boundaries. Compare those with fixed token windows on the same queries and context budget. [Azure’s chunking options](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents) cover the trade. Test [short, contextual descriptions](https://www.anthropic.com/research/contextual-retrieval) separately. A description can help identify a passage and can also disclose material from its parent. Invalidate both together.

## Give an embedding handler a contract

The current [search comparison](../score/ranking.md) uses SQLite FTS5, ordered events and a local TF–IDF projection with singular value decomposition. Its vocabulary, weights and basis come from eligible passages. Even a new basis with the same width can change the meaning of every coordinate.

For a future neural encoder, pair these operations with the index generation they serve.

| Boundary | What the caller needs | Probe |
| --- | --- | --- |
| Index | Source digest, span, permission scope, chunker revision, model digest, role, pooling, dimension, metric and normalization | Change the encoder without changing width. Build a separate generation, evaluate, then switch readers atomically. |
| Encode | Ordered IDs, one finite vector per input and an explicit overlength policy | Put a pickup last in an oversized passage. Split it or return a visible error. Reject missing rows, invalid dimensions and zero norms for cosine. |
| Query | The paired query transformation and the same vector space as the index | Try a short instruction against a long phrase description. Compare exact pitch and lexical routes alongside dense matches. |
| Return | Eligible source spans, rank, revision and reason for fallback | Withdraw the winning source after a warm lookup. Follow the result through context expansion, generation and preview. |

[Sentence Transformers](https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html) exposes query and document methods for asymmetric retrieval. [Ollama’s embedding endpoint](https://docs.ollama.com/api/embed) accepts batched input and a truncation flag. Set `truncate=false` for the boundary experiment. Keep the default studio usable with its existing local search. For a small catalog, benchmark an exact scan first. A dense scan costs order `n × d` operations per query for `n` vectors of width `d`. Compare an approximate index to that reference at the same filter scope and candidate limit.

## Choose a deployment from a measured constraint

| Observation | First comparison | What might get worse |
| --- | --- | --- |
| A few requests wait behind long prompts | One bounded lane, then chunked prefill and a swept token budget | Interleaving prompt work with decoding can change both time to first token and gaps between tokens. [vLLM scheduling](https://docs.vllm.ai/en/stable/configuration/optimization/) |
| Many independent sessions queue and a replica fits | Add a replica and route by outstanding work. Measure cold and warm traffic separately. | [Data parallel replicas](https://docs.vllm.ai/en/stable/serving/data_parallel_deployment/) use more memory and can lose cache locality. |
| One model exceeds device capacity | Compare quantization with sharding. Tensor parallelism splits work within a layer across devices. Pipeline parallelism assigns successive layer groups to stages. | Collectives add transfer time. Uneven stages and pipeline bubbles can dominate a single short phrase. Check supported shapes, links and peak memory. [vLLM parallelism](https://docs.vllm.ai/en/stable/serving/parallelism_scaling/) |
| Long prompts stall ongoing streams under load | Compare shared workers with separate prefill and decode pools | Moving attention keys and values between pools costs bandwidth, memory and handoff time. Measure the transfer with the real prompt distribution. [DistServe](https://arxiv.org/abs/2401.09670) and [Ray Serve](https://docs.ray.io/en/latest/serve/llm/user-guides/prefill-decode.html) |
| Repeated briefs spend time processing the same prefix | Compare cold requests with exact prefix reuse inside one trust scope | A prefix hit saves prompt work. Decode, source eligibility and validation still run. Keep generated-answer caches separate. [Prefix caching](https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/) |

A listener waiting for one complete phrase is choosing an application policy. A server can also collect independent requests into a [dynamic batch](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html). Continuous batching changes the active sequence set between generation steps. Each of those requests can still stream its own output. The players simulate application and queue decisions. They run locally on a CPU with browser audio. The deployment options above are experiments for a larger workload.

## Review the decision with another person or agent

Use the [Enterprise Human-AI Practitioner Registry](https://kindlight.systems/) to choose a question for the next pass. Keep the observed result with the score revision so another listener can reproduce it.

| Registry perspective | Ask during review | Evidence to hand over |
| --- | --- | --- |
| Orientation, site readings and population research | What can a new listener change before they know the term “retrieval”? | The first choice, audible difference and way back to the original |
| Collaboration field guide, core and narrative architectures | Which part belongs to the listener, arranger or scheduler? What survives a handoff? | One frozen request, one rejected alternative and the current accepted revision |
| Practitioner probes and skills | Can the next person change one input and predict a failure? | The [Python teaching exercise](../.agents/skills/teach-a-python-decision/SKILL.md), a neighboring event to preserve and the restored result |
| Visual fidelity and visitor language | Can the listener distinguish playing, queued, cancelled and committed without color? | The next pitch on screen compared with the actual scheduled buffer after pause and resume |
| Field Watch, research atlas and canonical evidence | Which observation came from a trace, a simulation or a live run? Which provider change would invalidate it? | Version, environment, input fixture, source link and a condition for rerunning |
| Costing and change | Did the extra model call improve a musical decision often enough to keep? | Compare one arranger with two using the same brief, permitted material, levels, queue waits and listening order controls |
| Privacy and disclosure | Does a trace expose a withdrawn phrase or private recording? | Keep stage times, outcome codes and synthetic IDs. Check exported diagnostics after withdrawal. |

**Run the next comparison.** Freeze the score, request mix and device. Separate cold model load, retrieval, queue, prefill, first output, first valid event, final validation and audio preparation. [Server metrics](https://docs.vllm.ai/en/stable/design/metrics/) explain model behavior. Record the host’s monotonic timestamps and the browser’s audio clock separately. Use durations or a measured clock mapping across processes. A scheduled sample and sound leaving a speaker require different measurements.

Compare on-time valid entrances, cancellations, eligible span recall at a fixed cutoff, false matches on absent requests, cost per kept phrase and the longest gap per line. Retain failures in the denominator for deadline comparisons. Show raw times for small runs. Estimate tails only with enough independent requests. Repeat with the listening order reversed. Scale the serving path only when the same score benefits.
