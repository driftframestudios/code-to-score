# Follow one glass attack through a reply

Choose the last eighth of bar 9. These recorded requests ask for a two-step pickup. Open the two printed WAV files and compare the sound at **3.75 seconds**. Both clips start on bar 8 and end after bar 11.

```sh
uv run --locked python -m score.trace push --case target --bar 9 --slot 7
uv run --locked python -m score.trace push --case other --bar 9 --slot 7
```

The target borrows the rhythm from bar 57. The fourth glass attack plays MIDI 73 at 17.75 seconds in the score. The alternate answer picks bar 49 from the same search. Its last attack arrives an eighth earlier. Ask for bar 57 to restore that pickup. At the same position in bar 10 the target plays MIDI 73 over Bmaj7. Use `--slot 2` to compare the second attack across the two bars.

## Replay a failure

Use `sparse`, `push` or `together` as the task. The recorder uses a fresh in-memory editor on revision zero for every case. The [coordinator](orchestrator.py) checks the proposal and renders the same stereo mix as the [session player](session.md). The trace reads the renderer's direct glass attacks. Delayed echoes and other instruments can still sound in an empty slot.

```sh
uv run --locked python -m score.trace sparse --case all --export
uv run --locked python -m score.trace sparse --case permission --off
```

| Case | What changes | What to inspect |
| --- | --- | --- |
| `target` | The recorded reply selects the target rhythm. | Compare the selected eighth with the original. |
| `other` | The reply selects another permitted source. | Compare the source bars before changing retrieval. |
| `permission` | The fixture withdraws the plucks grant during the reply. | Reopen permissions before trying again. The original plays. |
| `stale` | The fixture indexes the written rhythm in place of the source rhythms. | The two revision IDs differ. Refresh lookup before asking again. |
| `duplicate` | The scratch editor repeats the same Keep command. | Both receipts refer to revision 1. The saved session stays separate. |
| `late` | The worker waits 300 ms against a one-eighth cutoff of 250 ms. | The host keeps the original. Try requesting the reply sooner. |

## Read the clocks

- **Score time** counts stereo sample frames at 48 kHz. Slots 0–7 mark eighths in a bar. The selected event uses the original score time and the matching position in the clip.
- **Elapsed time** uses the host's monotonic clock. The report records bank preparation separately. The measured stages cover selection, retrieval, a recorded reply, validation, audio preparation and file handoff when reached. Stage durations include any scheduling time. The usable plan reaches preview after validation. The audio buffer reaches handoff before the clip is written. A fallback render runs after a stopped request.
- **Deadline** means the host's 45-second review limit. Only the late case sets a musical deadline. It tests a one-eighth window on the host clock.
- **Unobserved times** appear as `null`. The fixture runs locally with recorded choices. It has no model calls or external instrumentation. Queue wait, context packing, model load, prompt evaluation, generation, first token, actual playback and speaker onset remain unmeasured. Compare the same task and operating system before drawing timing conclusions. Use the [two-order comparison](compare.md) for listening preferences.

## Keep or clear the evidence

The command retains up to six reports in memory until it exits. `--off` skips the reports while the coordinator still applies its checks. `--export` writes the selected reports under `traces/`. Each contains fixed task and case labels, the operating system family, opaque references, versions, attempt and revision numbers, stage timings and stop codes. The source revision identifies the eligible bars and pluck positions. Prompts, raw replies, audio, paths and tool arguments stay outside the JSON.

The WAV files live under `rehearsals/trace/`. Another run replaces the clips for the same task and cases. An explicit export replaces the corresponding JSON. Delete the generated clips and reports to clear them. Existing files remain until replaced or deleted.

[Review a recorded suggestion](suggestion.md) · [Engineering evidence](../planning/engineering-evidence.md)
