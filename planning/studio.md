# Make the picture a way to edit the music

Open **Window Seat**. Tap a colored pluck, hear it in context and see the line that put it there. Move it one step or edit the slot in Python. Select the empty bars to the right and ask for an answer. Switch views while the music continues.

![Studio concept with a selected guitar call, editable Python, a two-ring instrument and a proposed answer](studio.svg)

The illustration is a design study. The Python pane combines the two inputs with the body of the film’s generator. The ring starts at twelve o’clock. Read the eight slots clockwise. The first implementation should compare the rack and the simpler two-lane view with the same phrase.

## Five ways into one arrangement

| View | Primary gesture | When to use it |
| --- | --- | --- |
| **Tape studio** | Load a cassette, select a region, turn a reel or type its value. A track strip shows what will play next. | Default for making a song. Keep the arrangement, active operation and transport together. Collapse the shelf while adjusting a part. |
| **Twin decks** | Play a call on one record. Shape a reply on the other. Drag a ring to rotate the motif or use step buttons. | Duets and small screens. An empty reply deck invites a second player, a rule or the local agent. The two rings in a single record still represent independent conditions. |
| **Python workbench** | Change a literal or move an operation in the left pane. The right pane follows its events and offers a plain audition. | Learn through building. Show the active source and affected notes ahead of style names. Expand a full editor only when requested. |
| **Patch bay** | Join a kick to a pad envelope or feed queue depth to a filter. Tap either end to inspect units, range and direction. | Explore how data moves. Show one active path with a labeled list equivalent. Mark a shared definition and a copied one differently. |
| **Two cubes** | Turn one face to choose a motif and another to change an operation. The current phrase remains playable. | Optional browsing study in [#12](https://github.com/driftframestudios/code-to-score/issues/12). Compare with paired lists. Keep the cubes if people can find an earlier choice and preserve the other selection as easily. |

Take the instant pattern editing of [Strudel](https://strudel.cc/workshop/first-sounds/), the repeating live parts of [Sonic Pi](https://sonic-pi.net/tutorial.html) and the ready-made combinations in [Learning Music](https://learningmusic.ableton.com/) as interaction references. Here the distinctive move is to select an audible result and get back to its cause. A visitor can stay in the music for the entire session. Explanations open at the point of interest.

## Turn a selection into a request

![Move the plucks onto the same three steps as the guitar, or pick a reference ending for a variation](reply.svg)

On the left, outlined circles keep the earlier positions visible while the new hits line up with the guitar. On the right, the musician chooses a reference by ear. Keep the order of the intervals, then preview how fitting the contour to the current key changes the exact pitches. These are alternative edits to the same passage.

A selection carries project revision, track, occurrence, range, source operation and the current mode. A visible brief adds the requested change, locked parts, timing, intensity, allowed sources and destination. Changing the selection updates the proposed brief. The musician sends it deliberately. A running turn retains its original scope.

| Select | Offer a direct edit | Offer a new request |
| --- | --- | --- |
| Empty track or section | Add a pattern and pick its opening phrase | **Write a section** with a length, instrumentation and a return to the existing hook |
| One call and the gap after it | Echo, reverse, shift or thin the phrase | **Answer here** with a register, rest window and response length |
| Overlapping tracks | Mute, solo, transpose or change the voicing | **Make room** by proposing an alternative for one unlocked voice |
| One instrument or envelope | Change attack, cutoff or send | **Soften the attack** while preserving note starts and loudness reference |
| Tape window or cue | Move the search boundary or pin a reference | **Find another ending** with the chosen rhythm and a different final pitch |
| Patch cable or Python call | Inspect the source, reverse effect order or split a shared child | **Show another way** to produce the same phrase. Preview an allowed transformation and show its code. |
| Trace of a missed reply | Reopen the current revision and choose a later entry | **Try a simpler answer** with fewer events and the same locked parts |

Keep the call, response and overlapping duet as separate editable lanes. Let a musician record pads from the keyboard first. Offer permission-based [Web MIDI](https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API) as an enhancement with a visible input selector and a reliable note-off path on disconnect. Audio recording and pitch tracking would need separate consent and accuracy checks.

## What can travel from the Native Investment Studio?

| Reference examined | Carry forward | Adapt or verify |
| --- | --- | --- |
| [Reel selector](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/reel-control.mjs) | Try `createReel(document, {label, choices, value, onSelect})` directly. Distinct choice IDs, `select`, `vary` and `dispose` give the host a narrow boundary. | A reel selects a voice, section or operation. The callback proposes an edit. Scope the [instrument styles](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/context-canvas-project-surface/context-canvas/styles/routes/studio-instrument.css) and supply theme variables. Dispose listeners on removal. |
| [Duration controls](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/time-controls.mjs) and [investment controls](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/investment-controls.mjs) | Keep the dial, readout, exact field and increment buttons together. | `mountDurationDials` writes staffing fields. Extract the gesture and value mapping for milliseconds, semitones or gain. Share one typed draft with the exact input. |
| [Arrangement surfaces](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/arrangement-surfaces.mjs) and [session rack](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/shared-session-rack.mjs) | Keep local add actions, parallel lanes, selected pads and a nearby editor. | Rebuild the projection around musical occurrences. The existing session and participant calculations belong to staffing. A musical transport needs a separate audio clock. |
| [Rack controls](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/rack-controls.mjs) and [motion](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/collaboration/native-investment-studio/motion.mjs) | Study the submit mirror, editor placement, return focus and reduced-motion behavior. | Submit one command from either view. Refresh from the accepted revision. Remove observers on unmount. Keep a moved editor's draft and selection. |
| [Tape styles](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/context-canvas-project-surface/context-canvas/styles/routes/studio-tapes.css), [Studio Rack contract](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/visual-fidelity-contracts/studio-rack/README.md) and [component lab](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/context-canvas-project-surface/context-canvas/studio-rack/lab.html) | Tape identity, tactile controls, sequencer grouping and state cues | Compare the actual pinned implementation with design studies. Check redistribution terms, notices, dependencies, typography and required assets before reuse. |

## Preserve the films' character

Use the cream paper, dark code panel, cobalt surface, mint, gold, coral and lavender from [the instrument drawings](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/duet_picture.py). Let each tape keep its own artwork. A rotating record tracks time. A patch cable reveals shared state. A translucent outlined lane shows a proposal. Give the playing take a solid playhead, the selection a bracket, the draft a label and keyboard focus its own contrasting outline. Use real text and enough line spacing to read Python indentation.

Use physical travel to explain the change. Move a cassette into the deck, let the correct spindle advance, then settle on the matching beat. Preserve a static state and step controls under reduced motion. When audio is muted, keep rests, late replies, dropped notes and preserved tracks legible. Use an event list for dense views. Announce a completed edit, error or new selection once.

- **Wide** keeps the tape shelf, timeline and instrument on one surface. The neighboring code view can replace the shelf. Anchor the editor to the selected lane.
- **Tablet** keeps the timeline above one active instrument. Touch a tape to load its preview. A pinned strip shows track, bar, playback and draft state.
- **Phone** puts the audible selection and transport first. Switch between instrument, code and request beneath them. Preserve the same selection and draft. Confine horizontal gestures to the sequencer. Leave vertical scrolling available and offer [tap alternatives to dragging](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html). Pair a dial with a native field and step controls, including for touch assistive technology.

## Let code be another instrument

1. **Inspect.** Show the actual trusted operation and the call that generated a selected event. Keep source version and line mapping. A generated illustration gets its own label.
2. **Edit.** Let a musician change supported arguments or reorder calls. A small grammar accepts named operations, literal values and explicit units. Build typed data, validate, then call a trusted implementation. Preserve incomplete text and the last playable revision. Programmatic updates carry the origin ID to prevent feedback loops.
3. **Explore Python.** Offer an optional full REPL in [#37](https://github.com/driftframestudios/code-to-score/issues/37). Export a copy of a phrase to a user-started Python session. Reimport a bounded result as a proposal. Keep a stable schema and digest for the base score. Compare this with an embedded kernel only after measuring a real creative limitation.

Python code can perform system operations. Treat the full interpreter as a musician-controlled development environment. Keep model proposals and imported data separate from code execution. A process boundary, [syntax tree](https://docs.python.org/3.12/library/ast.html) or [audit hook](https://peps.python.org/pep-0578/) alone provides insufficient isolation for untrusted programs. An embedded option needs a documented OS isolation model, scoped scratch storage, resource limits, interrupt, reset and verified cleanup.

[Technology choices](technology.md) · [Score](score.md) · [Plan](README.md)
