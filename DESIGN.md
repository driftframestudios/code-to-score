# From film to local rehearsal

Start with the [studio plan](planning/README.md) for the sequence of work. These decisions guide the first transfer. The [technology comparison](planning/technology.md) covers the browser and [the agent design](planning/agent.md) follows a request into an editable track.

## What carries over

An editor first reviews a short film in [Audible Patterns](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/84e2493842a883d54a33909728300f8b938a4bbc/planning/audible-patterns). Record its source revision and the expected result of a deliberate change. Use the reference lesson, cue generator, synthesis settings, camera composition and recovery checks together. Review the source license and preserve required notices on imported files. Keep upstream code under its original terms. Prefer a pinned source reference until a second experiment clarifies what should move.

| Decision | First experiment | Reason to change |
| --- | --- | --- |
| Execution | Python 3.12 and an isolated uv environment matching the reference. Begin with a standard library event trace. | Try a second language when a different runtime behavior teaches a new outcome. |
| Sound and picture | Reuse NumPy, Pillow and the checked PyAV movie writer. Inspect the decoded output with FFmpeg. | Try a local browser scene when interacting with source or a diagram improves a prediction. |
| Time | Keep musical position, sample index and presentation time explicit. At 120 BPM one eighth lasts 250 ms. | For a tempo map, compute absolute boundaries per section. Compare the last cue against the first for drift. |
| Live rehearsal | Start with offline renders and replayable edits. | Add a bounded event channel and an audio buffer clock when live answering becomes the lesson. Keep model inference and browser waits outside the callback. |
| Delivery | Run locally from a checkout. | Consider a hosted player separately when people need shared sessions and can define ownership, privacy, recovery and operating costs. |

## Teach one failure at a time

- **Ordering.** A motif name selects an ordered tuple. A chord keeps all the notes that share an onset. Compare FIFO and LIFO answers before adding delayed releases.
- **Flow control.** A third producer waits outside two occupied slots. Compare admission, explicit dropping and cancellation. Keep the backing pulse steady. Try a bounded fan-out with a slow consumer. A concurrency cap limits simultaneous work. A rate limit constrains arrivals over time.
- **Composition.** Schedule a sequence, then overlap the same phrases. Preserve each occurrence when a phrase is reused. Try separate sound and camera traversals when a flat trace becomes hard to edit.
- **Recovery.** A retry with the same ID and same edit should produce one change. A second editor arriving with an older revision can reopen the current phrase. Cache only reusable results with matching content, configuration and access scope.

## Collaborate on a track

Begin with a named motif, role, key or mode, tempo unit, meter, time range, version and rights. Try independent lead and drum parts with one owner of the bass register. Mood tags such as hopeful, restless, spare or playful are creative choices. Let the musician edit them. One person can vary rhythm while another changes the voice. Replay both against the same reference bar before accepting the combination.

The [LangChain rehearsal](planning/local-reply.md) retrieves two rhythms from the score. A fixed example or local model chooses a rhythm, attack and level. Python checks the complete reply against the current selection before preparing a preview. Compare [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs) and [MLX LM](https://github.com/ml-explore/mlx-lm) under the same musical deadline and workload. Test the actual adapter’s output against the same schema. Measure cold and warm latency, memory pressure, invalid replies and missed bars. An optional orchestration library earns its place when it simplifies cancellation or recovery. The person choosing the arrangement retains approval.

Treat a proposal as data. Validate a known operation, target, limits, revision, deadline and authorization before preview. Invoke trusted functions only. Keep the active score if validation fails or a reply arrives late. Record a synthetic replay case with ordered actions and audible outcomes. Track successes over repeated trials separately from first successful attempts. A person judges whether the arrangement works musically.

## Compare two controls

Use one selector for the motif and one for the rule. First establish the interaction with ordinary labeled lists. Then compare two linked cubes using the [Adjustable 2×2](https://github.com/driftframestudios/fractal-two-by-two) experience as a reference. Python can own the accepted schedule while a local viewer handles gestures, keyboard focus, reduced motion and the current playback position. Change just one selector and ask a learner to predict the result before playback. Keep the simpler view available.
