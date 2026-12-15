# Build a song around one phrase

A musician can start at the eight pads or open a written tape. Keep the call, try a different return, then reopen the saved arrangement. This is the design and check plan for issues #178 through #184.

## Decisions before integration

| Work | Model and ownership | Budget and failure to rehearse |
| --- | --- | --- |
| #178 Arrangement | An ordered list of sections references clips by ID. A repeated ID shares edits. Detaching copies one clip. Keep the playhead and the selected edit separate. | Up to 32 sections of 16 bars each, 32 undo steps and 256 KiB for an imported recipe. Validate the complete file before replacing a song. Check one linked edit, one detached return and an interrupted bank load. |
| #179 Gallery | Each view offers a small table of operations. Compile both sides to timed hits. Preserve voice overrides and camera choices in a canonical mix. | Lookup by view ID. Decode waves on demand. Verify that a delayed attack survives a bar boundary and edits survive a shared link. |
| #182 Voices | Separate musical notes, local voice names and provider families. Hold rhythm steady for a comparison. | Compare one phrase dry and with the band. Keep earlier Acid links playable. Change scale under one common note. |
| #180 Directions | Resolve one bounded model decision into three local alternatives. Separate the proposed score from the saved song. Keep a seed and the resulting parameters for replay. | One provider call per request. Limit the request to 2,048 bytes and the reply to fixed choices. Count distinct musical outcomes after locks. Cancel on edit and reject stale work even when a provider ignores cancellation. |
| #181 Transitions | Prepare the exit and entry together. Use Web Audio time to schedule the cue and draw the countdown. | Reserve 90 ms before the first affected attack. Try the same pickup at 550 and 560 ms before a 128 BPM downbeat. Late work leaves the current groove intact. Check return position and silence on dismissal. |
| #183 Inside this take | Identify the source where a decision is heard. Keep recorded evidence, simulations and measured requests separate. | Compare from the same musical position. One owner plays at a time. Switching pages or hiding the tab releases playback. |
| #184 Evals Lab | Compare onset lists with the same call and actual renderer. Live trials use an explicit request count and the selected provider. | Recheck all 254 calls in memory. Run bounded trials sequentially. Count failures separately. Test cancellation and preservation of the original with provider fixtures. |

## Delivery and debugging

Keep the home page under 100,000 bytes gzip and the Node archive under 100,000,000 bytes. Select a tape before fetching its instrument bank. Ship note events and reusable voices. Prepare upcoming audio ahead of its boundary. Release old buffers, sources and timers. An editor action can stop or replace pending work. Only the current request can publish a result.

Check the earliest place where the sound can change. Start with one editable Python example for a local decision. Follow it through a caller when the caller owns the failure. Use a browser when the audio clock, file access, focus or the page lifecycle can change the outcome. Use synthetic inputs for automation. Leave personal briefs, source audio and provider responses out of debugging output.

For a report, include the room, song, bar, selected part, source, operation, short failure code and whether the last good take remained available. Rehearse recovery from an invalid file, an interrupted request and a missing instrument bank. Compare a clean build with the compact delivery before merging.
