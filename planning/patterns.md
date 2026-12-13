# Choose what the music should do

Start with a musical action. **Build an instrument** opens the choices for making a voice. **Connect parts** opens the patch bay. **Change what happens next** opens the rules for a performance. Search by the Python name or pattern too. Each selection fills a short, editable region, explains the rule in working code and leaves the original take one action away.

The first three groups cover the complete catalog from [Design Patterns](https://www.informit.com/store/design-patterns-elements-of-reusable-object-oriented-9780201633610). They are subjects for exploration. A Python function, iterator, context manager or dictionary often supplies the implementation. Compare the [Python alternatives](https://python-patterns.guide/) before introducing a hierarchy. The groups below them cover additional programming, systems and musical idioms.

## Build an instrument

[Instrument work](https://github.com/driftframestudios/code-to-score/issues/39) starts with a held chord and a plucked reply. Keep the notes, timing and gain reference steady.

| Pattern | Start with this sound | Edit the mechanism and see what changes |
| --- | --- | --- |
| Factory Method | A channel creates a pluck when armed | Let a different channel implementation override voice creation. Keep the scheduling routine. Compare a supplied constructor callable. |
| Abstract Factory | A compatible lead, answer and drum kit | Swap the family in one move. Keep the role interfaces. Show which related voices changed together and why a single preset lookup might suffice. |
| Builder | A dry tone, then a shaped attack, echo and output stage | Assemble the same recipe in stages for a live patch and an offline render. Expose the incomplete patch and the point it becomes playable. |
| Prototype | A second tape based on the opening chord | Copy the patch and edit a nested envelope. Reveal which child values still belong to both tapes. Try an independent snapshot. |
| Singleton | Two project windows sharing a transport | Change tempo in one and hear both follow. Give each project its own injected transport and repeat. A process-wide instance teaches a scope problem here. |

## Connect parts

[Patch bay work](https://github.com/driftframestudios/code-to-score/issues/40) starts with an answer that repeats over the bar line.

| Pattern | Starting patch | Edit and observe |
| --- | --- | --- |
| Adapter | A MIDI note stream feeds a beat-based phrase | Translate velocity, pitch, note-off and time units. Inspect a pickup and a held note across the conversion. |
| Bridge | A plucked or sustained part with a live or offline renderer | Swap the rendering implementation independently of articulation. Compare event identity across the four combinations. |
| Composite | A repeated call with two overlapping replies | Move a child from sequence to parallel. See both the parent span and the later start positions change. |
| Decorator | A gate wrapped around a delay | Reverse the wrappers. Hear whether the last repeat survives. Inspect each stage on the return path. |
| Facade | One **Audition** action for a complex rack | Open the action to see compile, validate, prepare and schedule. Use the same lower-level steps separately to isolate a failure. |
| Flyweight | A hat roll reusing one sample | Change the pan of one hit. Inspect shared waveform storage beside independent gain, envelope and cursor state. |
| Proxy | An instrument that loads its sample on first use | Request the instrument while loading, then switch away. Check readiness and the selected revision before starting playback. |

## Change what happens next

[Performance rules](https://github.com/driftframestudios/code-to-score/issues/41) start with one trigger and a place for a reply.

| Pattern | Starting passage | Edit and observe |
| --- | --- | --- |
| Chain of Responsibility | A fill offered first to drums, then keys, then a rest | Change the first handler that can accept the meter. Follow the handoffs and stop at the chosen player. |
| Command | A recorded overdub | Undo, redo and retry it. Compare a fresh command with a repeat delivery of the same command. |
| Interpreter | A tiny language of notes, rests, groups and repeats | Change the scope of a repeat in the parsed tree. Hear which notes it includes. Keep this grammar separate from Python execution. |
| Iterator | A tape with a preview head and a playback head | Share one iterator, then give each head its own. Follow the position after a partial read. |
| Mediator | Two parts request the same bass register | Change the routing rule that assigns or moves the second voice. Show which parts communicate through the mixer. |
| Memento | A saved snapshot before the bridge | Restore the old mix while retaining the newer take in history. Compare saved state with the commands that led there. |
| Observer | Kick events duck a pad and trigger a delay send | Disconnect the send. The pad still responds. Show every active subscription and its release. |
| State | A pad opens harmony in a verse and cuts the drums in a break | Move the transition one beat later. The same trigger now arrives in a different state. |
| Strategy | A steady bass under alternative accent algorithms | Change from even spacing to syncopation. Hold meter, seed and chord progression fixed. |
| Template Method | A shared count-in, call, fill and return | Replace only the fill hook. Compare a subclass with an ordinary function taking a callback. |
| Visitor | A shared score tree | Send a transpose operation through answer nodes, then draw each occurrence and count voices in a separate visit. Distinguish the transform from observation. |

## Build with collections and algorithms

[Collections and graphs](https://github.com/driftframestudios/code-to-score/issues/42) and [timing and recovery](https://github.com/driftframestudios/code-to-score/issues/43) extend the [film catalog](pilots.md). The same musical part can teach several operations.

| Action | Choices to expose | Detail worth hearing or seeing |
| --- | --- | --- |
| Stretch a loop | list append, insert, remove, slice assignment, rebinding, clear then extend | Show which alias reads the new notes. Step between clear and extend to see the gap. Use immutable snapshots and an explicit handoff for playback. A language-level concurrency guarantee cannot be inferred from one interpreter run. |
| Move an accent | index modulo length, ring buffer, `deque.rotate`, a ninth step, reversed traversal | Rotating changes phase. Extending changes the cycle. An empty phrase needs a defined rest before modulo. |
| Make a chord | dict of lists, `defaultdict`, `Counter`, set, ordered deduplication, group by onset | Preserve repeated strikes and octaves until explicitly collapsed. `groupby` groups adjacent keys. Sort or accumulate when the input interleaves voices. |
| Assign a part | map updates and union, key collision, join by track and tick, list of simultaneous hits | Overlay a drum and a note at the same time. Show when a right-hand replacement loses a part. |
| Keep a take | nested shallow copy, targeted copy, deep copy, immutable records, copy on write | Display the shared child by stable local name. A frozen outer record can still refer to a mutable child. |
| Read a phrase | iterable, one-shot generator, comprehension, `next`, `zip`, strict pairing, `zip_longest`, materialization, `tee` | A strict read can emit a prefix before failing. Buffer a finite batch to check first. Show how far a lagging reader makes the other retain data. |
| Find an ending | windows, stride, overlap, prefix trie, set intersection, ordered alignment, stable sort, top k | Compare shared pitches with the correct sequence. Inspect the excluded boundary and the effect of a tie. |
| Shape a melody | seeded choice, weighted transition table, constrained random walk, map, filter, fold and prefix sums | Repeat a seed and operation version. Change one edge weight. Accumulate durations into absolute starts and inspect where a rest moves the next note. |
| Walk a score | recursion, iterative stack, depth-first and breadth-first traversal, directed acyclic graph, topological order | Hear siblings together or descendants in order. Schedule dependencies before consumers. Name the cycle. A feedback delay needs an explicit time step and bounds. |
| Read code as form | syntax tree, nested scopes, branches, loops, call trace | Let syntax depth open a filter. Switch to the executed path to hear the branch actually taken. Label a source-order reading separately. |
| Decide who plays | FIFO, LIFO, deque, priority heap, stable sort, round robin, weighted service | Distinguish arrival, due time, priority and fairness. A delayed reply can become eligible while a queue is busy. |
| Keep work bounded | producer and consumer, backpressure, drop, coalesce, semaphore, rate limit, token bucket | Hold one lane. Compare waiting, dropping and reducing display updates. Separate jobs in flight from arrivals per second. |
| Join or split voices | pub/sub, competing consumers, fan-out and fan-in, barrier, scatter and gather, resequencing, structured cancellation | Delay one subscriber. Compare one copy to every voice with a shared queue distributing work. Expose first completion versus all required results. |
| Recover a take | state machine, retry with a deadline, idempotency, optimistic revision check, transaction, compensation | Lose one acknowledgement. Verify which effect survived. A later undo is a new command. |
| Save repeated work | memoization, bounded LRU, cache-aside, single-flight requests, invalidation, circuit breaker | Change the ending or revoke access. Sharing an in-flight computation and caching a completed result have different lifetimes. |
| Compare performances | equal weighting, weighted scoring, hard constraints, ties, mean versus distribution, tail latency | Keep the same average delay but concentrate it on one attack. Show the recorded samples behind each summary. |

See the Python references for [collections](https://docs.python.org/3.12/library/collections.html), [iterator behavior](https://docs.python.org/3.12/library/itertools.html), [graph ordering](https://docs.python.org/3.12/library/graphlib.html) and [coordinated tasks](https://docs.python.org/3.12/library/asyncio-task.html). The messaging references distinguish [competing consumers](https://www.enterpriseintegrationpatterns.com/patterns/messaging/CompetingConsumers.html) from [resequencing](https://www.enterpriseintegrationpatterns.com/patterns/messaging/Resequencer.html).

## Build with AI and sound

- [Agent turns](agent.md) add routing, tool selection, structured output, bounded plan and act loops, parallel proposals, human approval, memory, observability and failure recovery. A musician can replay a recorded turn and change one decision.
- [Search](retrieval.md) adds chunking, sparse and dense retrieval, rank fusion, reranking, context selection, grounding and evaluation. Hear how the returned bars affect the answer.
- [Synthesis](soundscapes.md) adds modulation, envelopes, mixing and arrangement. Use a named mapping such as queue depth to cutoff with an explicit unit and range.

Give every new recipe a playable default, a visible parameter, a causal comparison and a way back. Separate the pattern demonstrated in a lesson from the architecture the application needs to maintain.

[Track builder](score.md) · [Plan](README.md)
