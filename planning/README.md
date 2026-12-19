# Plan and review Code to Score experiments

Use these plans to trace engineering choices and choose what to try next. Start with the observed result for a question about current behavior. Use the linked plans to see proposed changes and the replay that would test them. For startup and working routes, open the [repository README](../README.md).

[Play an engineering decision](learning.md) · [Run the local reply](local-reply.md) · [Open the interactive service blueprint](https://infratone.org/planning/ai-systems-service-blueprint?example=window-seat) · [Check the engineering evidence](engineering-evidence.md) · [Compare inference and retrieval choices](inference-and-music.md)

[Writing and checking the controls](studio-copy.md) · [Studio packaging and hosting](../docs/delivery.md) · [Compare the compact packages](compact-delivery.md) · [Audio test coverage](test-evidence.md) · [Evaluate skills and reference terms](context-study.md) · [Explore the 26 instruments](instrument-arrangements.md) · [Compare the film visuals](visual-instruments.md) · [See the instrument studies](studio.md) · [Explore the pattern catalog](patterns.md) · [Follow the studio issues](https://github.com/driftframestudios/code-to-score/issues/17)

![Window Seat with two selected bars, a Python operation and controls for auditioning the answer](studio.svg)

## Follow a change from a loop to a song

Start with [Free Play](../score/freeplay.md). Change the **Voice** and **Play style** on the answer side. Keep the pads fixed while you listen for the extra notes. Then open **Compare replies** to compare two written replies to the same call.

| Goal | What to inspect | What to bring back |
| --- | --- | --- |
| Change the sound | [Gallery](../score/gallery.py) and [player](../score/web/freeplay.js) | Which notes moved, which attacks the play style added and which settings survived reopening the link |
| Write a live drop | [Model choices](../score/directions.py), [chord lookup](../score/drop_context.py) and [player](../score/web/song-drop.js) | Which notes the model supplied, which the player moved and the first ordinary bar after the pickup |
| Plan a section | [Song design](free-play.md) and [direction choices](../score/directions.py) | The requested style, section length, tempo, meter and seed. Compare the six settings for a direction with the additional four notes and length in a drop. The browser builds the two alternatives. |
| Compare replies | [Evals Lab](../score/web/lab.js) and [listening check](../runbooks/README.md#compare-replies-in-free-play) | The first different step, trial count and time for each measured request. Record the musician’s preference separately. |

The [interactive blueprint](https://infratone.org/planning/ai-systems-service-blueprint) follows the same decisions through the local and hosted paths. [Read the blueprint source](ai-systems-service-blueprint.html). A song request uses one model call. Evals Lab repeats calls when you choose live trials. Use the [recorded comparisons](listen-before-routing.md#what-the-trials-changed) or browser rules to compare choices offline.

## Test a musical decision

- [Compare four models](listen-phrases.md) on the same six requests. Listen for the return of the beat before revealing who wrote each take.
- [Find the missing ending](chunking.md). Check whether search returns both appearances of the same phrase in different keys.
- [Trace the tools](../runbooks/trajectory.md) and [check the judge](../runbooks/judge.md). A draft that uses the right notes still needs permission.

## The first rehearsal

Start with [One note early](../score/reference/README.md#repeat-the-comparison). [#3](https://github.com/driftframestudios/code-to-score/issues/3) defines the editor's handoff and a second person's replay. Record the accepted source and the heard and visible cue. [#4](https://github.com/driftframestudios/code-to-score/issues/4) then brings that exact comparison to a local command. The [film inventory](pilots.md) gives later transfers the same starting point.

For the first interactive session, load **Window Seat**. Loop bars 9–10. Move the plucks one eighth earlier on the record and watch the source change from `(1, 4, 7)` to `(0, 3, 6)`. Both parts now strike together. Switch the second `if` to `elif` on a copy. The guitar takes the shared slots and the plucks disappear. Restore both parts. [Play the full arrangement](../score/README.md) or restore the original rhythm and try a different ending.

Run the [local reply](local-reply.md) to vary only the plucks in the written arrangement. Audition the candidate, undo the edit and keep playing. Free Play sends a selected call and brief on request. The saved Window Seat session also checks the revision before accepting a change.

## Where to work

| Start with | Design and implementation issues | Evidence to bring back |
| --- | --- | --- |
| A reviewed phrase | [Pilot transfers](pilots.md) · [#18](https://github.com/driftframestudios/code-to-score/issues/18) and [#38](https://github.com/driftframestudios/code-to-score/issues/38) | The original instrument, operation, changed event and undo path travel together. |
| A working loop | [Playback and score](score.md) · [#5](https://github.com/driftframestudios/code-to-score/issues/5) [#6](https://github.com/driftframestudios/code-to-score/issues/6) [#7](https://github.com/driftframestudios/code-to-score/issues/7) [#8](https://github.com/driftframestudios/code-to-score/issues/8) [#9](https://github.com/driftframestudios/code-to-score/issues/9) [#19](https://github.com/driftframestudios/code-to-score/issues/19) | Changing a phrase preserves its neighbors. A retry adds one edit. A missed frame leaves the beat intact. |
| An instrument | [Studio views](studio.md) · [#12](https://github.com/driftframestudios/code-to-score/issues/12) [#21](https://github.com/driftframestudios/code-to-score/issues/21) [#23](https://github.com/driftframestudios/code-to-score/issues/23) | A dial, exact input and Python call agree on one value. A selection survives the trip between views. |
| A full arrangement | [Soundscapes](soundscapes.md) · [#20](https://github.com/driftframestudios/code-to-score/issues/20) [#44](https://github.com/driftframestudios/code-to-score/issues/44) | The opening survives the second loop. A musician can lift a part and shape its voice. |
| An empty lane | [Pattern catalog](patterns.md) · [#22](https://github.com/driftframestudios/code-to-score/issues/22) [#39](https://github.com/driftframestudios/code-to-score/issues/39) [#40](https://github.com/driftframestudios/code-to-score/issues/40) [#41](https://github.com/driftframestudios/code-to-score/issues/41) [#42](https://github.com/driftframestudios/code-to-score/issues/42) [#43](https://github.com/driftframestudios/code-to-score/issues/43) | Adding a pattern makes music. Change its argument, compare its effect and recover the starting phrase. |
| A local collaborator | [Agent and workers](agent.md) · [#10](https://github.com/driftframestudios/code-to-score/issues/10) [#24](https://github.com/driftframestudios/code-to-score/issues/24) [#25](https://github.com/driftframestudios/code-to-score/issues/25) [#26](https://github.com/driftframestudios/code-to-score/issues/26) [#30](https://github.com/driftframestudios/code-to-score/issues/30) [#31](https://github.com/driftframestudios/code-to-score/issues/31) | A real offline model returns an editable part. A late answer leaves the current groove intact. |
| An example to borrow | [Search and memory](retrieval.md) · [#27](https://github.com/driftframestudios/code-to-score/issues/27) [#28](https://github.com/driftframestudios/code-to-score/issues/28) [#29](https://github.com/driftframestudios/code-to-score/issues/29) | A permitted passage plays from the right revision. A musician can remove it from the request. |
| An unexpected reply | [Evaluation](retrieval.md#measure-a-musical-outcome) · [#11](https://github.com/driftframestudios/code-to-score/issues/11) [#32](https://github.com/driftframestudios/code-to-score/issues/32) [#33](https://github.com/driftframestudios/code-to-score/issues/33) | Trace the first decision that changed the result. Edit that choice and compare the next take. |
| A possible extension | [Stack choices](technology.md) · [#13](https://github.com/driftframestudios/code-to-score/issues/13) [#34](https://github.com/driftframestudios/code-to-score/issues/34) [#35](https://github.com/driftframestudios/code-to-score/issues/35) [#36](https://github.com/driftframestudios/code-to-score/issues/36) [#37](https://github.com/driftframestudios/code-to-score/issues/37) | Compare a second language, hybrid search, MCP, parallel arrangers or a full REPL with the working baseline. |

## What can run together

- After [#3](https://github.com/driftframestudios/code-to-score/issues/3), one contributor can catalog instruments while another reproduces the first command. The approved examples can feed local indexing while the player grows.
- After [#4](https://github.com/driftframestudios/code-to-score/issues/4), split the work across motif data, scheduling and the visible trace. Use a single revision and event fixture across all three. Once a human can keep or undo an edit, test the same operation with a recorded model response.
- Build the gateway and coordinator against the same tool contract. Develop the search and context path alongside them. Join those paths in a free composition, then try a live exchange. Finish transferring the other pilot families in parallel.
- Use the GitHub dependency links for prerequisites. [#1](https://github.com/driftframestudios/code-to-score/issues/1) records the handoff. [#17](https://github.com/driftframestudios/code-to-score/issues/17) tracks the studio outcome. Keep experiments in their own milestone until they demonstrate a useful improvement.

## Review one change

Use [rehearse a change](../.agents/skills/rehearse-a-change/SKILL.md) to compare a cue, [audition a palette](../.agents/skills/audition-a-palette/SKILL.md) to compare instruments and [review a proposal](../.agents/skills/review-a-proposal/SKILL.md) to check an agent turn. For a new input format, check [expansion before allocation](https://github.com/driftframestudios/gist-registry/tree/main/.agents/skills/bounded-representation-admission). For a cancelled render, trace [resource ownership](https://github.com/driftframestudios/gist-registry/tree/main/.agents/skills/interruption-safe-resource-ownership) through cleanup.

Keep one small synthetic example in the review. Give the next contributor the input, the affected event, what stayed put and how to replay it. A listener's preference and a musician's decision to keep a take are separate observations.
