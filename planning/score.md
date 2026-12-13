# Build a track from Python operations

Start with an empty drum lane. Choose **Schedule hits**, then **Echo switch**. The studio supplies a snare, a switch and a second hit. Move the switch past the first hit. The first snare dries up while the second keeps its echo. Open the Python to see what broke the tie.

This is a proposed [track builder](https://github.com/driftframestudios/code-to-score/issues/22). [Which hit goes first?](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/ties.py) already plays the comparison.

## Make a sound before asking for settings

Each operation carries a small, playable input, named parameters with units and bounds, a trusted implementation, a source reference and a way to undo the edit. Drop it on empty space to make a new phrase. On a selection, preview what it would replace. A musician can pin a note, detach one occurrence, edit the shared phrase or turn generated events into ordinary notes. When an edit overlaps a pinned note, audition the alternatives before replacing it.

| Add | Music the studio can supply | What the musician can change |
| --- | --- | --- |
| Composite | A two-bar call followed by a two-bar answer | Put them side by side for four bars or stack them for two. A sequence adds child spans. Parallel playback uses the latest child end, including start offsets. |
| Visitor | Walk the arrangement and transpose each answer down an octave | Limit the operation to a voice, section or occurrence. Compare a pitch-changing visit with a read-only visit that draws the same notes. |
| Factory | Build a pluck, filter envelope and sympathetic echo from one instrument choice | Switch the whole voice configuration with the rhythm held fixed. For a single preset value, look up its name in a dictionary. |
| `heapq` | A switch and snare arrive together, then another snare lands | Use a persistent insertion number to break ties, then reorder the events. A timestamp sets eligibility. A separate ready queue can choose priority among eligible jobs. |
| List, tuple, slice and iterator | An eight-note bass figure with one note lifted out | Rebind, mutate, freeze or consume it. Expose the affected references and the next note each reader gets. |
| Dictionary, set and keyed join | Repeated melody over a chord | Group simultaneous voices under one onset. Convert to pitch classes with `pitch % 12` before deduplicating. Choose voicing and order explicitly to turn the set into sound again. |
| Stack, FIFO and rotating deque | Three calls on tape | Reverse the response order, rotate the starting point or give ready voices a turn each. A longer loop shifts phase by a different rule. |
| Bounded queue and delayed queue | A canon with an echo two beats later | Fill the queue. Compare wait, skip and cancel. Show scheduled time, admission and actual release separately. |
| Observer and fan-out | A kick opens an answer and ducks a pad | Send a tick to each subscriber. One shared consumer queue divides work. Give each subscriber its own capacity and unsubscribe action. |
| Strategy and state | Keep the chords and move from a sparse verse to a swung turnaround | A strategy chooses how to make a rhythm. A state transition determines when the section changes and which transitions can follow. |
| Decorator and ordered functions | A note enters a delay and a gate | Move the gate across the delay. Let each effect own its tail and reset. Show the call order. Start with a tuple of functions for simple edits. |
| Command and history | Overdub a guitar answer | Keep, undo and redo a take as revisioned edits. A retried command has one result. |
| Flyweight | Fill a bar with hats sharing one immutable waveform | Change velocity and pan on one hit. Hear the same phrase and inspect shared storage. Each voice owns its envelope and playback position. |
| Selection, repetition and validation | An answering part with a missing accent | Compare independent conditions with `elif`, then pair notes and accents. Let complete pairs play, check the whole phrase first or give a missing accent a default. |

A representation can change while the sound stays identical. Show the changed references, memory use or error point in that case. Keep any extra demonstration tone on a separate, switchable channel.

[Explore all pattern families](patterns.md) to choose an operation, a musical setting and the visible evidence for each comparison.

## Trace one bar

Use zero-based eighths here. On a 4/4 bar at 120 quarter notes per minute, slots 3 and 7 start at 750 and 1,750 ms. At 48 kHz those attacks land at samples 36,000 and 84,000. Each hit reads the current sound once.

```python
from heapq import heappop, heappush

events = [(3, "switch"), (3, "hit"), (7, "hit")]
pending = []
for serial, (slot, action) in enumerate(events):
    heappush(pending, (slot, serial, action))

tone = "dry"
heard = []
while pending:
    slot, _, action = heappop(pending)
    if action == "switch":
        tone = "echo"
    elif action == "hit":
        heard.append((slot, tone))

assert heard == [(3, "echo"), (7, "echo")]
```

Swap the first two input entries. The first hit now hears the dry snare. A heap keyed on `(slot, action)` also plays it dry because the strings sort alphabetically. Use [Python's queue guidance](https://docs.python.org/3.12/library/heapq.html#priority-queue-implementation-notes) for equal keys and payloads that lack an ordering. A fixed score can sort once. A heap earns its cost when new events arrive between removals.

## Give the score one owner

| Record | Fields that survive an edit | Who changes it |
| --- | --- | --- |
| Project revision | Parent, track IDs, selected sound versions, tempo map, meter groups, seed and rights | The editor accepts a command. Undo creates a new revision from an earlier one. |
| Phrase definition | Stable ID, ordered immutable note and rest values, beat units and explicit span | An edit creates a new version of the definition. Nested mutable children need their own snapshot. |
| Occurrence | Instance ID, definition version, parent path, start, repeat and overrides | A local edit changes one occurrence. A shared edit lists every affected use. |
| Operation | Kind and version, typed arguments, inputs, scope, seed, source digest and span | A control, code edit or model proposes the same data. The trusted handler validates and expands it. |
| Event | Occurrence path, operation ID, onset, gate duration, pitch, velocity, voice and stable tie order | The compiler derives events. A source map links each event to its inputs and generated code. |
| Preview | Base revision, proposal ID, generation, affected bars, events, audio and cue references | The transport auditions a copy. The editor can discard it or ask to keep it at the next safe boundary. |

Bind selection to stable identities. Recompute source offsets after edits. If an operation disappears, return to the enclosing phrase and keep its draft. If several inputs contribute to a note, list them. If an operation removes a note, show the missing event in the comparison.

Count expanded occurrences, samples, voices, effect tails and depth **before** allocating buffers. Use the current ancestor path to detect cycles so two siblings can use the same phrase. Cap repeats and use saturating length estimates. A small graph can expand exponentially. Traverse in time proportional to visited occurrences and emitted actions for a bounded per-node operation, plus ordering costs. Multiply by active voices and samples for synthesis. A heap with `q` pending items costs O(log q) per push or pop. Cache only immutable, versioned results with a memory limit.

## Keep playback independent of model time

1. **Compile.** Store rational beat positions, tempo with pulse unit, and meter groups. Integrate elapsed seconds across tempo segments, then round each absolute boundary once for the output sample rate. Derive lengths by subtracting boundaries. Keep sustained gates, rests, release tails and swing explicit.
2. **Prepare.** Python prepares a bounded horizon of PCM and cue data off the audio path. Give each window a revision, generation and absolute interval. Keep the accepted windows playable during a proposal. Send compact control data separately from audio.
3. **Play.** A user gesture starts or resumes the browser audio context. Create a new [buffer source](https://developer.mozilla.org/en-US/docs/Web/API/AudioBufferSourceNode) for each scheduled start. Schedule against the audio clock with a measured lead time. A browser timer can refill a queue. The audio clock determines attacks. Generalize to an [AudioWorklet](https://developer.mozilla.org/en-US/docs/Web/API/AudioWorklet) only after a measured need for custom processing.
4. **Draw.** Follow output position with [getOutputTimestamp](https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/getOutputTimestamp) where available. Calibrate the fallback against a shared marker. Coalesce obsolete display positions. Preserve every command and reconstruct the view after a seek or reconnect. Respect each film's own frame rate for offline output.
5. **Switch.** Reserve a future boundary beyond the prepared lead time. Swap a complete generation with a short gain transition where appropriate. Retire old nodes, release held notes and clear scheduled repeats. Expire a candidate that misses the cutoff and keep the last good loop. A visible resume control reanchors a suspended transport.

For the [transport experiment](https://github.com/driftframestudios/code-to-score/issues/19), reopen a 12/8 loop after a pause. Delay the drawing thread, then compare its last onset, the next bar and the visible playhead. Measure device output separately from decoded audio. A passing offline render establishes the score's timing. A device run establishes what the performer can hear while editing.

[Studio views](studio.md) · [Soundscapes](soundscapes.md) · [Plan](README.md)
