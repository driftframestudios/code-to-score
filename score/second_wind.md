# Arrangement tapes

Compare the same five notes in two arrangements. In **Velvet Hours**, the piano plays them over two broad beats per bar. In **Low Orbit**, listen for the glass bells and the spaces before the snare. For a closer comparison, choose **Lead sounds** and switch from Silk to Hollow. The attacks, C minor riff and three backing parts stay in place.

| Tape | Pulse | Listen across the change |
| --- | --- | --- |
| Low Orbit | 132 BPM, 4/4 | The whole band drops out for the final eighth before bar 25. |
| Slow Glass | 120 BPM, 4/4 | The ambient trap hook makes room for the rhythm from Neon Rain. |
| Night Dye | 120 BPM, 4/4 | Two beats under the same rising notes lead to a pulsing guitar and a descending answer. |
| Cirrus | 60 dotted quarters per minute, 6/8 | A four-note reply grows to ten notes before the guitar returns in triplets. |
| Slipstream | 120 BPM, 4/4 | A metallic bell comes back over a slower drum pattern. |
| Violet Hour | 60 dotted quarters per minute, 6/8 | Each pair of bars follows the film’s 12/8 pulse. Listen for the space after the second answer. |
| Deadline | 120 BPM, 4/4 | A pluck misses the cutoff by one millisecond. The guitar answers its return in reverse order. |
| Velvet Hours | 72 dotted quarters per minute, 6/8 | A low 808 holds the root under the brushed rim and late backbeat. The band returns at bar 25. |
| Static Bloom | 112 BPM, 4/4 | A half-time kick opens the verse. Reversed guitar swells answer the breakbeat. |
| Switchback | 128 BPM, 4/4 | A low trance pulse rolls between kicks. A phonk bell doubles the pluck. The house beat returns after the snare roll. |
| Lead sounds | 140 BPM, 4/4 | Compare Silk, Sweep, Hollow and Ember. A half-time bridge leads into a keyboard answer. |
| Counterlight | 125 BPM, 4/4 | A three-three-two piano figure becomes a phonk hook. A sweeping bass and broken drums lead into eight bars of acid house. |

The six tapes from **Slow Glass** through **Deadline** each run for 64 seconds at their original tempo. In the five songs with a **Call** section, the **Reply** track plays the saved Cloudflare and local MLX responses. You can mute that track, write a new part or restore the original. The tape plays offline. Deadline uses the timing of a simulated stream.

The original film scores keep their short endings. The tapes carry the phrases into new sections and finish with a pickup into the next pass.

The arrival starts one beat before the change. Harbor plays a short brass pickup. Glass swells into the downbeat. Wood divides the pickup into thirds. If the pickup has started or is less than 90 ms away, a tempo change takes effect at the next section. The player tunes the arrival to the incoming bass note. Higher notes release sooner.

## Follow the piano through Counterlight

A saved song uses section 7 for **Pickup**. I kept that ID when I added **Acid house** and **Felt reprise**. A new arrangement plays sections in the order of their starting bars.

At 0:31 the piano trades four bars with a half-time kit. Listen for the echo crossing between speakers. A reversed chord and four plucks lead into the phonk refrain at 1:01. At 1:17 the drums drop back to half-time.

In **Return** at 1:24, solo the bass to hear the sweep. The low note holds its pitch as the higher harmonics rise and fall. The [synthesizer](second_wind_voices.py) reduces the overtones to six bits and mixes them with a clean fundamental. Bring back the drums to compare the broken rhythm with the even kicks in **Acid house** at 1:48. By 2:03 the [original piano part](counterlight.py) is back. Five notes fade out, leaving the three accents that lead into **Pickup**.

## Give the band a groove

In **Describe the music**, start with “Use Drift phonk. Bell lead, minor, falling.” Then ask for a drop in Arrangement. The first take keeps Drift phonk. The model writes the phrase and chooses the other parts. The studio makes two more takes for comparison.

“Dark R&B groove, electric piano” works too. For a surprise, describe the feeling or name two styles. The model can choose the groove. These cues apply to both local and Cloudflare proposals.

## Keep the return you like

Select **Refrain**, choose **Repeat linked section** and move the repeat later in the piece. Choose **Make section independent** on the return, then **Drums** and **Shuffle parts**. Play two versions and keep one. Add a separate **Reply**. The drums keep their rhythm while the new instrument answers your call. **Original parts** restores the written backing and reply.

While the song plays, change the tempo or lead, move a section or undo an edit. Playback follows the same occurrence, even when two choruses share their notes. If you shorten a section past the current bar, the player returns to its first bar. Removing the part you hear moves playback to the next section, or the last remaining section at the end. Choose **Loop → Selection** to hear one part while you work on it.

**Hear the transition** plays up to two bars on each side of the entrance. Use **Return to song** to go back early. If you were playing, the song resumes from your earlier position. If you were paused, it stays paused. The first section receives a pickup when the song loops back to it. **Play from selected section** starts on the downbeat.

**Download song JSON** stores a small JSON file with the section order, linked edits, sounds, timing and mixer settings. Give your sections names you’re happy to share. The song references studio instruments. Keep the studio to play the file again. A mix link covers the eight-bar loop. The original recording from a floating record stays in the instrument session.

## Make one edit

In a scratch copy of [the score](second_wind_score.py), replace only the first chord in the example `progression("F D G C", 5)` with `B`. Predict the first and fifth entries, then run the check.

```sh
uv run --locked python -B -m unittest discover -s tests -p test_second_wind.py -v
```

Both entries change to `B`. The middle three stay put. Restore the example and rerun it. The letters are short lookup keys for bass notes and chord voicings. For instance, `F` uses MIDI 42, F♯, in the bass. Each section starts its own chord sequence.

## Trace a sound

[Python](second_wind_parts.py) writes the attacks for the band. The [film arrangements](film_arrangement.py) can also include a fifth track for the original replies. Each attack points to a [synthesized note or drum hit](second_wind_voices.py). The [exporter](second_wind.py) measures the stereo mix four times per bar for the overview. It writes one `wind-*.js` file per tape. Keep those files beside the studio when copying it for offline use.

The [player](web/tapes-bank.js) loads the selected bank and reconstructs stereo sections at 48 kHz. The browser synthesizes pads, piano, bass and several other voices in short batches on first play. It builds the brass, glass and wood pickups from the timing and instrument settings in the score. Repeated notes share a sample. The remaining pitched sounds use 16 bits. Hats and noise swells use 8 bits with more resolution for quiet sounds. Section playback includes the preceding notes and echoes that reach its opening in the source arrangement.

[Studio guide](../README.md)
