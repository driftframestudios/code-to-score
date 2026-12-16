# Give the next phrase room

A singer may want a gap in the chorus and a run of notes in the turnaround. In [five recorded briefs](../EVALS.md#replay-the-five-films), Gemma used the last gap every time. That worked for the vocal brief. The rising cascade called for more attacks. Evaluate the choice against the request before spending another call.

## What changes the sound

- **Ambient trap and cloud rap.** Keep the sub centered. Duck the backing under the kick, leaving the dry comparison lead alone. The film renderer uses a fast onset and a 100 ms exponential recovery. Its envelope at time t in seconds is `exp(-10*t) * (1-exp(-1300*t))`. The strongest overlapping envelope wins. This keeps consecutive hits from multiplying attenuation. [Mixing Bass](https://www.soundonsound.com/techniques/mixing-bass) explains the low-frequency trade-offs.
- **Drag and phonk.** Leave the falling figure in place and compare a kick on every beat with a half-time backbeat. One synthetic bell or rising texture can mark the return. Vary the gaps and measure the first changed onset. A [groove study](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0094446) found stronger average responses for intermediate syncopation in its stimuli. Use that finding to choose a comparison and ask listeners which groove they prefer.
- **Alternative R&B and trap soul.** Keep the chord and singer’s entry fixed. Shorten the reply before thinning the harmony. In Violet hour the line climbs in both takes. The local version leaves six more gaps.
- **Arpeggios.** At 120 BPM a quarter is 24,000 frames at 48 kHz. A fast cycle adds notes after 3,000, 6,000 and 9,000 frames. Open rise uses 12,000 and 24,000. Skip and settle uses 6,000 and 18,000. New ornaments yield to the next note in that part and to the bar line. Fast cycles preserve existing scores. The player reserves the next downbeat even if a model is still working.
- **Level and dynamics.** Check the change in mono and stereo at the same loudness. The live mixer already softens peaks with a hyperbolic tangent. A second full-mix compressor changes attacks and releases for every instrument. Keep that out of the default until a level-matched test exposes a benefit. See [compressor design and detector behavior](https://aes.org/publications/elibrary/elibrary-page/?id=16354). The films target −14 LUFS as an editorial choice. All five encoded scores measured −14.1 to −14.0 LUFS and at most −3.4 dBTP. The [AES streaming recommendation](https://aes.org/wp-content/uploads/2026/10/20210924_TD1008_v3.13.pdf) describes codec headroom. Device playback still needs a listener.

The key arc keeps its list immediately below. A vertical pair of edge dials would reserve both sides for gestures and leave less room for the two phrases. A horizontal arc and direct rhythm pads keep touch scrolling available. The 3+3+2 pad groups eight eighths in 4/4. For a true compound beat, start Velvet Hours in 6/8. [Compound notation](https://musictheory.pugetsound.edu/mt21c/CommonRhythmicNotationErrors.html) puts three eighth notes under each dotted quarter. A future change of meter inside an existing song would need versioned beat units, integer frame edges and a rule for keeping the imported call.

## Six ways to help the musician

The hosted Worker uses a structured Llama reply. The comparisons below informed the offline player and the local producer. Longer sessions and a change in the hosted model remain open questions.

1. **Choose a transition.** The hosted Worker asks Llama for six musical settings. For a one-bar change the player uses one of them. Clef Flash chose the effect directly from a short list. [Decision models](https://developers.cloudflare.com/workers-ai/concepts/decision-models/) return scores for each option. The study checks the choices, total probability and winning score. A new set of listener picks would help test how often a close score warrants a second preview.
2. **Offer a contrast.** Evals Lab plays three disagreements on a shared backing. You can choose either performance or say both fit. The player keeps one pick per prompt in page memory. A mix edit clears it. Compare rhythms by their actual attacks before offering alternatives. With one open gap, every answer can land on the same note.
3. **Look up a sound.** Each phrase ID ties a passage to its source digest. The Vectorize trial uses a namespace per catalog generation. Create [metadata indexes](https://developers.cloudflare.com/vectorize/reference/metadata-filtering/) for meter and family before ingestion. Check the first ID through a filtered lookup before timing the queries. Join the returned IDs to the local catalog and verify permission, revision and musical constraints again.
4. **Give a local model a small decision.** The producer uses the same LangChain prompt, async generation and strict parser for a new rhythm and a requested groove. A single fitting option goes straight to the listener. [Structured output](https://docs.langchain.com/oss/python/langchain/structured-output) varies by provider. The adapter takes one attempt per role and keeps tracing off.
5. **Resume a longer session.** A future producer could save approved local IDs, selections and a score revision across visits. On resume check permissions and model identity again. [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) can replay the beginning of a node. Keep scheduling and publication outside that node. The present review needs only one in-memory turn.
6. **Check what came through.** [Clef Omni](https://developers.cloudflare.com/workers-ai/models/clef-omni/) compared the five published excerpts. Use the written notes for attack counts. A musician can judge whether a line leaves enough space to sing.

## What the trials changed

### A drop on the next bar

On December 15, 2026, the [transition study](../tools/turn-study.mjs) used ten synthetic briefs. Seven specified an effect in everyday language. One was open-ended, one muted the drums and one muted the whole band. The silent case stopped locally. The other nine ran through the Worker handler with a fresh one-call stand-in for the visitor budget and through Clef Flash. Both used live inference. Llama received its usual arrangement request. Flash had the transition descriptions and the eligible choices. This compares two request designs as well as two models.

| Brief | Llama | Clef Flash |
| --- | --- | --- |
| Speed up the snare | Roll | Roll |
| Leave the chords hanging | Fake-out | Air |
| Repeat more quietly | Echo | Echo |
| Cut out twice | Fake-out | Fake-out |
| Build a wash of brushes | Swell | Swell |
| Slow the backbeat | Swell | Half-time |
| Pull the tape backwards | Rewind | Rewind |
| Surprise me | Swell | Half-time |
| Leave space with drums muted | Withheld a drum effect | Echo |

Flash matched 7 of 7 explicit requests and Llama matched 5. Clef 2 ran only on the four disagreements. It chose Air and Half-time for the two named effects, Fake-out for the surprise and Air for the quieter mix. Counting distinct legal effects gave seven for Flash and five for Llama. These seven named requests each test one effect once. Keep the hosted route in place while listeners compare the three playable disagreements. The study collected zero listener votes.

At 120 BPM in 4/4, a two-second bar leaves 1,910 ms before the player commits the next source. Median request times were 1,301 ms for the Worker and 246 ms for Flash. Each of the 22 calls by itself finished inside that window. The slowest took 1,873 ms. That leaves only 37 ms for other work. These estimates start on beat one and exclude browser and hosting overhead. A sequential second opinion can miss the downbeat.

In Chromium and WebKit, a cue at 1.821 seconds reached the two-second seam. A cue at 1.944 seconds left that bar intact and played at four seconds. The seven effects produced seven distinct stereo results on Low tide with seed 11. With every part muted they all produced silence. The player waits for the next available bar.

### Compare a complete phrase

On December 15, 2026, the [phrase study](../tools/figure-study.mjs) sent four Free Play drops and four Arrangement transitions through the local Worker handler. Each brief went to all three routes once, rotating which went first. Full Llama chose four notes individually. Compact Llama and Clef Flash chose among eight phrases. All three picked the effect and other musical settings.

These inputs isolate the handler. The browser usually adds a style hint to the Free Play text. Two requests used Cirrus with a 4/4 meter, while the tape plays in 6/8. Repeat the comparison with the actual tape and controls before estimating a visitor’s wait.

Each cell gives the effect and elapsed milliseconds, including live Cloudflare inference and local validation. The timer excludes the public relay, browser and playback. Full and compact used the same Llama 3.3 70B model. Compare the formats as well as the models.

| Brief | Target effect | Full Llama | Compact Llama | Clef Flash |
| --- | --- | --- | --- | --- |
| echo | Echo | Echo · 2,772 | Rewind · 1,266 | Echo · 141 |
| kit | Half-time | Fake-out · 2,327 | Echo · 1,440 | Half-time · 298 |
| air | Air | Half-time · 1,539 | Half-time · 1,864 | Air · 151 |
| swerve | Open | Air · 1,542 | Air · 1,580 | Roll · 360 |
| cascade | Glass cascade | Glass cascade · 3,964 | Glass cascade · 1,734 | Glass cascade · 168 |
| low | Undertow | Undertow · 2,028 | Undertow · 1,575 | Undertow · 216 |
| double | Double tide | Timeout · 15,002 | Double tide · 1,534 | Double tide · 140 |
| night | Open | Afterimage · 1,844 | Pressure wave · 2,205 | Undertow · 152 |

Flash matched all six targets. Each Llama format matched three. Full Llama missed the 15-second study deadline on Double tide. That counts as a miss. The two open briefs had no target. Of the 24 requests, 23 returned valid plans. Median times for those plans were 2,028 ms for full Llama (7), 1,577.5 ms for compact Llama (8) and 160 ms for Flash (8).

Compact matched all three named Arrangement transitions and missed all three named Free Play drops. Full Llama matched two transitions and one drop. With the drums muted, full Llama chose Echo and compact chose Rewind.

On the seven briefs both Llama requests completed, compact used 1,970 input tokens and full used 3,536. Compact used fewer input tokens on all seven, and finished sooner on four. Flash supplied no token counts.

Try Flash next in a listening comparison. Keep Llama as the default while comparing the same songs in both orders at matched levels. The target checks only the effect. Listen to the notes, rhythm and landing, then measure how often each take reaches the next available bar on a phone. One run per brief gives a starting point for that test.

### Search for the right passage

[Fourteen queries](../score/retrieval_trial.py) covered sixteen approved passages. Recall averages the fraction of expected IDs recovered in the first five results on ten positive cases. The other four need an empty answer. Compare the same queries three times locally and twice through the remote index. The timer excludes index setup. Remote times include embedding the query, the network, retrieval and local checks.

| Search | Recall at five | Correct empty answers per round | Median | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Exact pattern | 60% | 4/4 | 0.003 ms | 0.048 ms |
| Text with BM25 | 50% | 4/4 | 0.073 ms | 0.151 ms |
| Exact, then text on a miss | 90% | 4/4 | 0.031 ms | 0.147 ms |
| Vectorize with BGE Small | 35% | 3/4 | 349.7 ms | 429.1 ms |
| Exact, then combined rankings | 90% | 3/4 | 349.6 ms | 429.1 ms |

A listener previewing only the first result would hear a match on nine of ten requests with local search and seven with combined rankings. For “sparse single answer,” local search put the right phrase first. The combined route put it second. The report calls this measure `first_hit_rate`. Four requests need pitch order. Exact search sees that sequence. The two description indexes include the instrument, operation and timing, leaving pitch validation to the local check. This comparison measures those design choices together.

Vectorize changed one ranking across repeats. The other methods repeated their rankings. The combined trial charged remote time even on exact hits. Both remote methods offered results for a missing bowed cello. Every method missed the lone pluck. Improve that phrase description and repeat on unseen paraphrases before considering another index. The player keeps local search.

The completed [index trial](../tools/vector-study.mjs) embedded 44 texts. Sixteen records at 384 dimensions used 6,144 stored dimensions. Insertion plus 29 lookups including the readiness check counted 17,280 queried dimensions. At [Vectorize paid rates](https://developers.cloudflare.com/vectorize/platform/pricing/) beyond the included allowance, those units would cost about $0.000173 for queries and $0.0000031 for a full month of storage. These estimates exclude embedding, generation and the first setup attempt, which timed out waiting for readiness. Both temporary indexes were removed.

### Can a model count the answer by ear?

The [audio study](../tools/listen-study.mjs) compared four seconds starting at 8 and 12 seconds in each published film. Clef Omni called all five pairs equal. The scores agree in three films. Cirrus goes from four attacks to ten, and Violet hour from eight to two. A score check catches both. [Repeat the studies](../EVALS.md#repeat-a-study) with the fixed inputs before trying other music.

## Stop before another model call

The current request paths use fixed roles. [The coordination guide](../runbooks/coordinate.md#stop-at-a-decision) lists their limits. A server can refuse extra calls in its own request. A separate MCP client controls how many new requests it starts.

The [local producer](../score/producer.py) reserves each dispatch before work starts. A single Free Play link fixes the revision. It compares the heard eighths and groove, so two reply names that play the same pattern count as one state. The musician may ask for a groove after hearing the reply. The whole turn allows two generations and three tools in 30 seconds, including that pause. An edit starts a new request with a new link.

[LangChain middleware](https://docs.langchain.com/oss/python/langchain/middleware/built-in) offers model and tool call limits. Set both and preserve the shared counters across workers and resumes. A [LangGraph recursion limit](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT) bounds graph steps. A single parallel step can still start several tools, so count dispatches too. End on a typed reason and return the last accepted take. A timeout stops waiting. A runner that already received the prompt may still finish it.

## Where to draw the boundaries

Keep the existing [coordinator](../score/orchestrator.py) and [gateway](../score/gateway.py) separate. Window Seat owns authorization and publication. The local studio owns model selection, the transport owns the clock, and MCP exposes bounded comparisons. The new [score trace](../score/mix_trace.py) is pure Python so the [offline comparison](../tools/five_takes.py) and the mix server read the same two bars.

A late or stale result leaves the current music playing. Keep manual controls available. For a routing change, compare request time, downbeats reached, distinct performances, listener picks and cost per kept change on fresh material.
