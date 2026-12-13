# Open a song already in motion

Offer a shelf of full arrangements. Open the selected song at its first playable section, with **Play**, **Loop selection**, **Solo**, **Edit** and **Start empty** nearby. Sound begins on a deliberate gesture. While the verse plays, the musician can prepare a reply for a later section. A small form strip keeps the entire song within reach.

These are original briefs for the [starting library](https://github.com/driftframestudios/code-to-score/issues/20). Durations describe one complete pass at the written tempo. The arrangements can repeat indefinitely. They still need scoring, listening and seam checks.

## Four starting tapes

### Window Seat · 3:12

**96 bars, 4/4, quarter = 120.** F♯maj7, Bmaj7, G♯m7, C♯7. Open on muted bossa guitar. Let the top note of the guitar become the first pluck of an ambient trap answer. A low D♯ under F♯maj7 turns the chord into D♯m9.

- Bars 1–8 introduce the call. 9–24 answer it on offbeats. 25–40 give the bass to a short sawtooth while the shaker continues. 41–48 strip back to keys.
- 49–64 bring in a two-step kit. 65–80 stack the two phrases. 81–88 trade four-bar calls. 89–96 let a rim echo reach into the opening guitar. Give the bass to one instrument at each handoff.
- Turn the two-ring record to move the plucks. Switch between independent conditions and an exclusive branch. Tap the empty half of a bar to request a reply with the guitar locked.

### Night Ferry · 3:36

**144 bars, 6/8, dotted quarter = 80.** Velvet electric piano with A♭maj9, Cm9, Fm9 and D♭maj9. A quiet lo-fi pulse becomes a rolling neo-soul groove. Let bowed guitar harmonics take over the top voice.

- 1–16 establish the two big beats. 17–48 give each tape its own pickup. 49–72 bring the lines together. 73–88 hold the drums back under a guitar swell. 89–120 bring the bass back under a second ending. 121–144 turn through B♭m9 and E♭13sus4 toward A♭.
- Move a jack to separate a shared chord. Change one pickup from the cassette. Compare a local override with a linked edit when the theme returns.

### Glass Signal · 3:00

**96 bars, 4/4, quarter = 128.** D♯ minor, B, F♯, C♯. Begin with a filtered dub chord. Open the saw into a bright synthwave line, then fragment it into a garage break and an acid-trance answer.

- 1–8 expose the delayed chord. 9–24 add dry drums. 25–40 shift to syncopation. 41–48 leave a single send ringing. 49–64 land the breakbeat. 65–80 put a short resonant reply in the gaps. 81–96 close the filter and let the last two repeats cross the seam.
- Drag a switch before a snare or use **Move earlier**. Rearrange the effects rack and inspect how the first hit changes. Keep harmony on its own clock. Solo the drum track to hear how repeated delays create a roll.

### Long Exposure · 3:12

**32 bars of 5/4, 16 of 7/4 and 16 of 4/4, quarter = 105.** The form has 336 quarter notes. Start with Dadd9, A/C♯, Bm11 and Gmaj9 in the Halo register. Stretch a clean guitar into a shoegaze wash and let a post-rock tremolo lift emerge from it.

- 1–16 articulate 3 + 2. 17–32 answer in 2 + 3. 33–48 move to 3 + 2 + 2. 49–56 let the whole band hit together. 57–64 return to the opening guitar on a four-beat pulse. Keep quarter-note duration steady across meter changes.
- Change grouping independently of meter. Move one delayed entrance across the transition. Show the seven keys opening into two reply lanes. At the loop boundary, restore the five-beat grouping and keep the quarter-note pulse.

## Make the sound editable

Keep each pilot's exact instrument settings and arrangement version in the [collection](pilots.md). Offer **Plain**, **Halo**, **Velvet** and the original named variants where each fits. Halo and Velvet include different meters and motifs in the ordering film. Separate **Change voice** from **Load arrangement**. A voice audition holds the events and gain reference steady. Loading the arrangement shows the meter and phrase changes before replacing anything.

| Selection | What to expose | What to preserve |
| --- | --- | --- |
| Oscillator | Sine, triangle, filtered saw, square or variable-width pulse, noise color and seed | Limit upper partials relative to the sample rate. A symmetric square has odd harmonics. Changing pulse width changes the spectrum. Keep a smooth sub under the short saw. |
| Articulation | Amplitude and filter envelopes, attack, decay and release in milliseconds, sustain as a level | Release starts at the current value, even during attack. Smooth parameter changes to avoid clicks. Compare a soft guitar attack with its stronger predecessor at matched perceived level. |
| Motion | Rate, sync division, depth, phase reset, detune, glide and note priority | Keep stepped sawtooth bass and sliding voices as separate choices. Show pitch in musical intervals. An octave doubles frequency in equal temperament. |
| Space | Pan, width, room, feedback, pre-delay and send amount | Check a mono fold, headroom, bounded feedback and the tail after the note ends. Keep the dry attack legible. |
| Feel | Groove offset, swing subdivision, triplets, humanization seed and group accents | Separate 3 against 4 over the same span from loops with different bar lengths. A half-time snare changes the feel while the clock stays put. |
| Transition | Dropout, false drop, rewind, tape stop, turnaround, ratchet, send throw, chop, shimmer and filter rise | Store start, span, affected voices, automation and return state. Keep an intentional rest distinct from a missed event. |

For the [signal experiment](https://github.com/driftframestudios/code-to-score/issues/44), let a queue fill from zero to four items. Connect its depth to the pad filter, mapping each step to half an octave from 400 to 1,600 Hz. Smooth the cutoff. Keep a bypass and a visible mapping. The louder or brighter passage is a choice the musician made, independent of queue semantics.

## Listen to the join

Render through the loop boundary with enough lead-in to establish effect state. Compare the join with uninterrupted playback. Preserve sustained notes and tails according to the saved policy. Crossfade only where it suits the material. Reset seeded choices at a defined boundary. Keep a separate ending for **Stop after this pass**. Verify that repeated loops preserve the first attack, the expected total sample position and a bounded number of live voices.

[Studio](studio.md) · [Score](score.md) · [Plan](README.md)
