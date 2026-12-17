# New arrangements for the instrument collection

Choose a programming question, then change one thing while the other parts play. Each proposal pairs a musical idea with a check you can hear or see. Use the linked instrument guides to hear what works today.

The twelfth Arrangement tape, [Counterlight](../score/second_wind.md), carries the tour figure into a piano motif, a half-time breakbeat and a dark phonk refrain. The overdriven bass leads into eight bars of acid house before the piano returns. [Free Play](../score/freeplay.md#play-the-arpeggiator) and [Turnaround](../score/arpeggio.md) share its chord positions.

## What you can play now

[Afterglow](../score/afterglow.md) shares one bank of synthesized instruments across five complete songs. Select a cue, mute a part or play over the score.

| Song | Tempo | Where the arrangement changes |
| --- | --- | --- |
| Encore | 120 BPM | The drums return at 0:44. At 2:00 an arpeggio plays the chord one note at a time. |
| Black Ice | 120 BPM | Dark phonk turns into four kicks per bar at 0:24. The kit drops out under the pulsing pad at 0:40. |
| Rain Room | 120 BPM | Bossa guitar meets the answering pluck at 0:24. At 0:48 the cascading melody rides over ambient trap drums. |
| Folded Light | 160 BPM | A repeated piano figure runs through chopped beats at 0:24, fast snare rolls at 1:00 and a quiet return at 1:24. |
| Night Signal | 128 BPM | A jazz melody trades bars with the drummer at 0:15. The dance refrain opens at 0:30 and returns in half-time over B minor at 1:00. |

[Free Play](../score/freeplay.md) and Arrangement share a workspace above the [instrument collection](../score/home.py). Use them to assemble a song from the comparisons below. The [topic list](../score/topics.py) pairs each instrument with the programming decision it demonstrates.

## Where to start building

1. **Give the player a melody to follow.** Start with the [shared wheel](../score/web/figure-wheel.js) in Free Play and [Turnaround](../score/arpeggio.md#play-the-tour-wheel). It comes from the Afterglow arpeggio at 0:12 in the Code to Score tour film. Sixteen spokes follow an eight-step figure twice per bar, with the pitch in the center. In the [tour comparison](../score/tour.py), switch the fourth chord index from 1 to 3. In the original F♯ major seventh figure, the fourth pluck rises from A♯ to E♯ and the fifth stays on E♯. Keep the [drop countdown](../score/web/turn-art.js) separate. Its spinning orb adapts the seven-beat drawing in [Which change survives?](../film-sources/audible-patterns/change_picture.py).
2. **Carry one phrase between instruments.** Start with Window Seat, First note in and Tape windows. Compare the same guitar figure as a rhythm, a timed stream and a search result. Send the chosen take to Free Play with its original timing. Keep the editable rhythm alongside it.
3. **Build the full song.** Add the arrangement and recovery comparisons first. Use the scheduling and data structure studies to write fills and contrasting sections. Try bossa at 96 BPM, a dark R&B verse at 80, dance at 128 and breakbeats at 160. Match tempos for the first comparison. Play the new section against the saved take before keeping it.

### Source material

The [film interludes](../tools/bumpers/README.md) have [editable scores](../tools/bumpers/cues.py). **08 Measure the Music** opens with fingerpicked attacks at 0, 0.25, 1.25 and 1.5 seconds over G, Em, C and D. **07 Twice the Input** pairs two lead sounds, Ember and Silk, over Dm, B♭, Gm and A. Its interludes start at 0:00 and 0:32. To develop the passage around 0:25, use the [Split time breakdown](../score/web/turn-score.js) as the starting point.

[Audible Patterns](../score/tapes.md) is a series of short films that pair Python edits with audible changes. Borrow the marked tape from [One space left](../film-sources/audible-patterns/space_picture.py), the horizontal bands and flower-shaped reels from [Who edited the old take?](../film-sources/audible-patterns/revision_picture.py) and the [drum and delay study](../film-sources/audible-patterns/order_music.py). Keep the original film cues available for comparison.

## Proposed arrangements

**Both options under each instrument are future work.** Each heading gives the current instrument and its computer science topic. The linked guides or source describe the existing behavior.

### Compose a song and compare takes

#### [Window Seat](../score/README.md) · Control flow with `if` and `elif`

- **Bossa duet.** Rotate the guitar against the opening of Measure the Music until two attacks coincide. Switch to `elif`. The guitar takes the shared slot and the pluck keeps its following note.
- **Gospel house.** Set the branch order with two stacked pads. Move the organ above the brass. On a shared downbeat only the organ sounds. Separate their entries to hear both again.

#### [Write a piece](../score/sketch.md) · Change scope and write protection

- **Dark R&B bridge.** Protect the kick and snare, then preview a piano bridge. Compare the drum events before and after keeping it. Their pitches, times and levels match.
- **Festival refrain.** Paint a range over bars 5–8 and request an octave answer there. Listen across the boundary. The opening four bars keep their original melody.

#### [Pattern studio](../score/patterns.md) · Priority queues and the Visitor pattern

- **Drift phonk.** Give a bell and a snare the same priority and deadline. Reverse their insertion order. The first item gets the single available slot.
- **Orchestral dance.** Apply a Visitor to the answer parts of a nested refrain. Each answer rises twelve semitones. The call and drum events retain their original values.

#### [Four soundscapes](../score/soundscapes.md) · Data integrity and version checks

- **Dub return.** Save an echo just before a 6/8 section ends. Reopen the same edition. The echo lands on the saved eighth and its decay crosses the section boundary.
- **Odd-meter club mix.** Shorten a seven-beat section in a new edition. Open an older edit targeting beat seven. Show the affected section and keep the current mix playing while the player chooses a compatible score.

#### [Studio rack](../score/rack.md) · State transitions

- **Tape dub.** Drench a rimshot in delay during a drum break. Turn the dial. Cancel the preview. The next uncommitted hit restores the saved echo time.
- **Cloud rap.** Keep a filtered refrain on one cassette, browse to another, then undo the first change. The second cassette retains its filter and the restored tape shows its earlier setting.

#### [Afterglow](../score/afterglow.md) · Indexing and signal mixing

- **Anthem exchange.** Tap a note in the Night Signal refrain to change the pitch that feeds its reversed reply. Edit the final note and hear the first answer move an octave below it.
- **Piano through glass.** Crossfade a two-bar Folded Light passage into a gated piano part. Solo each side, then compare the mix. Both playheads meet after three seconds at 160 BPM.

#### [Film tapes](../score/tapes.md) · Regression testing

- **Breakbeat replay.** Pin the same snare roll in two versions of the delay study. Highlight the first changed echo. The dry snare starts at the same sample in both.
- **Shoegaze duet.** Save a reference take with a late harmony. Move only its entrance and replay both takes. Mark the first changed frame and play the unchanged opening back to back.

### Follow a model decision

#### [Hear the pickup](../score/listening.md) · Multi-agent orchestration and retrieval

- **Trap turnaround.** Bring the pickup into a half-time breakdown. Remove bar 57 from the permitted sources. Compare both arrangers over the same bass. Trace the replacement to bar 49 and hear the last pluck move from step 7 to 6.
- **Bop exchange.** Give one worker the melody and another the drum response. Hold the second worker’s reply past its deadline. The melody starts on time and the trace identifies the fallback drum take.

#### [Hold the common tones](../score/voicing.md) · Ranking and provenance

- **Velvet chords.** Add a warm electric piano to a dark R&B chorus. Favor the closest voicing over an octave leap. Tap the fifth pluck to reveal its source chord and pitch. The first four notes keep their places.
- **Club lift.** Pin the bass and rank two upper voices by melodic range. Reverse the ranking weight. The wider hook wins and its source identifier follows it into the preview.

#### [First note in](../score/stream.md) · Streaming and batching

- **Rain cascade.** Layer a glass arpeggio over the descending plucks from Rain Room. Feed it the recorded response chunks. Switch from streaming to batching. The first pluck shifts from 500 to 1,000 ms while the guitar continues.
- **Brass entrance.** Give the anthem a four-note brass pickup. Delay the final chord tone by a millisecond beyond the admission deadline. The batch waits out the phrase. The stream retains its earlier accepted attacks.

#### [Tape windows](../score/windows.md) · Chunking and overlap

- **Bossa ending.** Drag a four-note frame across the bar line. Reduce the stride from four to two. A window now starts at index 6 and catches the complete ending. Let that match cue the guitar’s return.
- **Trap stutter.** Overlap two search results that share a hi-hat. Compare raw matches with unique event IDs. Both frames light up together and the mixer plays one attack.

#### [Trade phrases](../score/duet.md) · Task cancellation

- **Velvet duet.** Play a five-note guitar call against a half-time beat. Ask for a harmony, then transpose the guitar during the wait. The earlier reply expires. The new answer fits the chosen key and the beat continues.
- **Witch house echo.** Cancel a long answer after its first strike. Let that strike ring out. A late callback leaves the remaining slots empty until a new phrase starts.

#### [Who plays next?](../score/relay.md) · Concurrency and idempotent retries

- **Dance entrance.** Split a dance hook between two workers. Hold back the keys while the guitar is ready. Toggle independent starts and a joint entrance. Compare the first guitar attack against the same kick.
- **Drum trade.** Simulate a lost receipt for a snare edit and retry with the same request ID. Show both attempts beside the single applied roll.

#### [Follow a choice](../score/decisions.md) · Root cause analysis and branching

- **Missing bell.** Compare a source with an empty slot against a branch that suppresses the same hit. The recordings sound alike. The first difference in the trace identifies the cause.
- **Refrain repair.** Restore a skipped answer by changing only the branch that handles simultaneous attacks. Solo the unaffected bass to confirm its pattern stays fixed.

### Change the clock or the order

#### [Turnaround](../score/arpeggio.md) · Iterator state

- **Spiral house.** Insert one rest on the wheel and switch between holding and advancing the index. The silent slot stays fixed. The center shows the different pitch that follows it.
- **Slow glass.** Play a falling line over a half-time beat. Start the second bar midway through the pattern. Carry the cursor into a new chord, then reset it at the boundary. Let the previous tone decay. Only the reset take starts the new chord at index zero.

#### [Crossing point](../score/phase.md) · Rational time and least common multiples

- **Three-note accents.** Accent every third eighth with a low drum in 4/4. At 120 BPM the accent and bar return together after 24 eighths, or six seconds.
- **Seven eighths.** Keep the three-note group on even eighths in 7/8 at 135 BPM. Light the three rings for phrase, bar and quarter pulse. They meet after six bars. Repeat the passage to check for drift.

#### [Seven](../score/seven.py) · Buffering and edit deadlines

- **Tight pickup.** Keep the 113 BPM guitar running. Queue an earlier bass note 120 ms before the next bar, then 60 ms before it. The second edit crosses the 90 ms guard and enters a bar later.
- **Paused break.** Pause a 7/8 breakbeat after the next bar is committed. Edit its last hat and resume. The committed bar keeps the old hat and the following eligible bar gets the edit.

#### [Interlock](../score/interlock.md) · Scheduling algorithms

- **Bop chase.** Give the bell and guitar opposite ends of a swung phrase. Reuse arrival seed 19. Switch from round robin to earliest deadline first. A bell occupies step 8 in the first take and the guitar reaches its downbeat in the second.
- **Two-stage drop.** Submit a burst of low-priority rolls before a single urgent kick. Reserve a slot for the kick. Count the displaced rolls and mark the kick’s deadline on the drum lane.

#### [One space left](../score/queue.md) · Queue backpressure

- **Flying tape.** Send three plucks into two slots. Use the first empty slot on the flying cassette to cue a bass answer. Choose Wait or Drop newest. The third pluck lands on beat seven or leaves a rest there.
- **Drill burst.** Slow the consumer during a snare run. Compare dropping the oldest hit with waiting for space. Mark the discarded hit on the cassette and keep the backing tempo fixed.

#### [Lists and cubes](../score/selector.md) · Stacks and queues

- **Glass reply.** Double the first note in the bass and turn the order cube. Queue opens with C♯ and Stack opens with A♯. The rests stay fixed.
- **Octave canon.** Copy three notes into two deques. Let the voices read from opposite ends an octave apart. The outside notes trade places and both parts meet on the middle pitch class.

#### [One note early](../score/reference/lesson.py) · List aliasing and mutation

- **Chill phonk loop.** Remove a note through a second reference to the melody. The bell repeats one eighth sooner. Restore the list to return to the original downbeat.
- **Countermelody.** Copy the pitch list before reversing it for the answer. Compare with a shared list. The independent copy leaves the opening melody in its original order.

### Shape the sound and route the parts

#### [Signal rack](../score/modulation.md) · Queue depth and auditory feedback

- **Witch house swell.** Map the last four kick hits before a drop to incoming tasks. Fill the queue one note at a time. The filter opens as the count rises. Reverse the mapping and hear the same chord darken.
- **Breathing bass.** Make queue depth control the speed of a bass wobble. Drain the queue on the downbeat. The wobble slows while the kick holds its tempo.

#### [Note Atlas](../score/atlas.md) · Graph and tree traversal

- **Family refrain.** Give each branch its own instrument. Switch between breadth-first and depth-first playback. Give the first child a descendant. The second child sounds before that grandchild only in the breadth-first take.
- **Returning bass.** Draw an edge back to the root of a bass pattern. Mark visited nodes. The loop closes visually and each reachable note sounds once per pass.

#### [Build an instrument](../score/families.md) · Factories and shallow copies

- **Bossa to cloud rap.** Change a single lead, then swap the family that creates both voices. The first edit preserves the answering guitar. The family change replaces both sounds.
- **Shared attack.** Give two piano patches a shared envelope. Lengthen the attack on B, then repeat with an independent copy. Only the shared version changes A.

#### [Who gets the fill?](../score/routing.md) · Chain of Responsibility, Observer and Mediator

- **House fill.** Tap the final kick to send one trigger through a chain, then broadcast it to subscribers. Hear the first available bass alone, then the pad joining it.
- **Octave traffic.** Drag a brass stab down to the bass register. Let a mediator move the brass above a busy bass. Mute the bass. The brass returns to its written register while the trigger stays on the same step.

#### [Double Take](../score/patchbay.md) · Decorator pattern

- **Drum echo.** Add a breakbeat to the last two bars of a dance refrain. Wrap Delay with Gate, then reverse the order. One take cuts the last repeat and the other lets it decay into the break.
- **Crushed keys.** Put a bitcrusher before a fading delay, then after it. Solo the quiet repeats. The first path fades a fixed texture, while the second quantizes each quieter repeat again.

## Shared controls and acceptance checks

- Keep Play, Stop and the selected comparison within reach. Put the two variants on labeled pads. Offer a single list for longer song menus. Follow the [control layout](controls-in-reach.md) on phones, with 44 CSS pixel targets, keyboard access, vertical scrolling and pinch zoom.
- Show the playing part and the pending edit separately. Drive highlights from the audio clock. For reduced motion, keep a stationary pointer, note name and current step. Pulse only the audible Arrangement tape.
- Preserve the original take and its release tails. Compare the changed attack, a neighboring event and the restored take. Run a complete loop and pause near a boundary. Check both narrow and wide layouts in Chromium and WebKit, then listen on a phone.
- Let Python prepare a repeatable score and the browser schedule it. Reuse samples by pitch and duration. Measure the compressed change before adding a new voice. Keep the movie files and review WAVs outside the deployed player.
- Start with recorded decisions or local rules. Label fresh model requests, check the returned notes and scope, and let the player keep or discard each preview. Save the event times, source IDs and version needed to reproduce the comparison.

[Planning index](README.md) · [Instrument topics](../score/topics.py) · [Film and instrument comparisons](visual-instruments.md)
