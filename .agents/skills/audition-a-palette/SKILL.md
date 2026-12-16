---
name: audition-a-palette
description: Compares voicings, dynamics and effects against a plain take. Applies when a new sound could mask a programming example, change the apparent rhythm or become the default.
---

# Audition a palette

## Contract

- **What** — Prepare a pair of takes that let a listener judge both tone and the clarity of a particular event.
- **When** — A contributor changes a voice, envelope, effect or backing, or needs to explain why two arrangements sound alike.
- **Boundaries** — Use original synthesis or material cleared for the session. The score defines the event. A listener judges clarity and preference. The editor chooses what to keep.
- **Result** — A reproducible comparison with one predicted cue, a plain fallback and a record of which judgments still need a listener.

## Rule: Separate the change in the code from the change in sound

Ask what the listener should be able to identify. Use one phrase with a nearby event that stays fixed. Note the source revision, meter, tempo unit, key, chord, seed and listening position.

1. **Check the operation.** Compare the written and edited phrase in the same plain voice. Hold the backing, timing grid and gain fixed. If the event itself moved unexpectedly, [trace the change](../rehearse-a-change/SKILL.md) before adjusting the mix.
2. **Change the voice.** Compare the same events with and without the proposed effect. When the lesson depends on hearing a difference between two operations, replay both operations with that effect.
3. **Return to the mix.** Listen at comparable levels, then quietly and in mono. A louder result can dominate the choice. Keep any listening gain adjustment separate from the rendered samples used for measurement.

For a timbre change alone, start at step 2. A new melody or meter needs its own plain take. When audio is pending, give the editor a prediction and a replay route.

## Turn a sound request into one edit

| Listener request | First comparison | Listen for |
| --- | --- | --- |
| Softer lead | Lower the upper partials before changing the attack. | Can the listener still place the first note against the click? |
| Wider chord | Detune the sides of the backing slightly. Keep the lead centered. | Does the cue survive a mono mix? |
| More space | Vary the delayed copies with the original attack held fixed. | Does a tail cover the next rest? |
| A stronger pulse | Repeat the first sixteenth with the same pitch and onset. | Can the listener distinguish the repeat from a new note? |

[The Afterglow player](../../../score/afterglow.md#fade-between-sounds) offers **Original** and **Shaped**. Begin with all three effects at zero. Raise one amount at a time. Compare after the fade completes. Switch back to **Original** to check the reference.

## Verify a repeat before changing the rhythm

In [the Python voice generator](../../../score/afterglow_voices.py), Glitch repeats part of the waveform within the same note. At 120 quarter notes per minute, the first sixteenth lasts 125 ms. Predict which interval changes, then run this from the repository root.

```sh
uv run --locked python -B - <<'PY'
import numpy as np
from score.afterglow import RATE, voice

dry = voice("pluck", 78, 0.7)
repeat = voice("pluck", 78, 0.7, glitch=1)
n = RATE // 8
print(np.allclose(dry[:n], repeat[:n]))
print(np.linalg.norm(repeat[n:2*n]) > np.linalg.norm(dry[n:2*n]))
print(np.array_equal(dry, voice("pluck", 78, 0.7)))
PY
```

Expect three true results. The opening samples agree within numerical tolerance. The second interval has more energy in the shaped note. Rendering the dry voice again reproduces the original samples exactly. A listener can now decide whether the repeated attack obscures the next note.

## Rule: Preserve the order and the clock of a phrase

For an arpeggio, write the chord indices in order, including repeats, the starting position at a chord change and the last release. Hold the harmony, bass and tempo fixed. A set of pitches drops the repeats.

- **A repeated pitch.** In [the two-take rehearsal](../../../runbooks/arrange.md), the fourth pluck begins 375 ms after the kit returns. The fifth starts at 500 ms. The fourth note’s echo arrives at 563 ms, after the fifth attack. [The generator](../../../score/afterglow_cues.py) yields each note and its echo together. Compare cue times before removing an apparent duplicate.
- **A moved attack.** In [the film tape player](../../../score/tapes.md), snapping 460 ms to a 250 ms grid and then adding 100 ms gives 600 ms. Reversing the operations gives 500 ms. Transferring the Velvet example into a longer bar also stretches both positions. Return to the study loop for the original clock.
- **A late suggestion.** Record when a valid reply arrived and when the player scheduled it. [Review the proposal](../review-a-proposal/SKILL.md) if a cancelled or expired reply appears in the mix.

## Completion

Hand over the take IDs, relative replay command or player controls, changed parameter, cue times and the switch back to the reference. Ask which take makes the event easier to identify and which one the listener prefers. Record the editor’s choice separately. Keep recordings and private session details local.

When the cue disappears, isolate the lead, then bring back the preceding tail, backing and effects one at a time. Reopen the comparison at the first layer that hides the cue. Keep the current take available throughout.
