# Film tapes

Take a part from an Audible Patterns film and hear it over a complete song. Build the player from the repository root and open the printed address.

```sh
uv run --locked python -m score.tapes
```

**Audible Patterns** chooses the film. **Film arrangement** chooses a score or mix. **Play** repeats a short study of the decision with studio voices. Select another comparison to hear its effect. The green dots mark attacks in the part. Gold squares mark a second voice where the comparison needs one. Use **Solo part** to isolate the notes. An empty part gives silence in solo.

Tap a note to mute it. Choose **Afterglow pluck** to carry a phrase into the Super Reel sound. **Play the part in** adds the phrase to a soundscape on its own lane. The full song loops. **Backing** isolates the written arrangement. Return to **Study loop** to hear the source pitches. The tab remembers each film's comparison, arrangement and muted notes. **Restore notes** clears mutes for the selected comparison. Reload to start over.

One example is **Does the order matter?** Choose Velvet, then compare the two orders starting at 460 ms. Snapping first puts the second attack at 600 ms. Delaying first puts it at 500 ms. In Window Seat, a 1,500 ms phrase spans a 2,000 ms bar, so those attacks move to 800 and about 667 ms. The nearest available pitch from that bar's written voicing replaces each pitched note. Drum hits keep their sound. Returning to Velvet restores the original timing.

## Add the original recordings and artwork

Start with one film. Run this command from Code to Score to build **Where did the ending go?** with its full soundtrack and both camera views. The [bundled sources](../film-sources/README.md) supply the score and artwork. The first setup may download Python packages.

```sh
uv run --locked --with pillow==11.3.0 --with skia-python==144.1 --with av==19.1.0 python -m score.tapes --film ending
```

Open the printed address. Compare **Cue 14 s** and **Cue 28 s** to hear how an overlapping window finds the ending. Run `uv run --locked python -m score.catalog` to look up another key. Replace `ending` with that key to add the film and all its mixes. For example, `--film duet` includes the earlier guitar.

Check the camera fonts before rendering. On machines without Avenir Next, Menlo or Georgia, install the DejaVu font family where the system font manager can find it. Include Sans, Sans Bold, Sans Mono and Serif. If Pillow reports “cannot open resource”, check that it can find `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf` and `DejaVuSansMono.ttf`, then rerun the command. The ordinary studio runs with browser fonts.

To render the full collection, allow about 550 MiB for the local recordings and pictures.

```sh
uv run --locked --with pillow==11.3.0 --with skia-python==144.1 --with av==19.1.0 python -m score.tapes --originals
```

Keep `rehearsals/originals/` beside `rehearsals/tapes.html`. **Cue** plays the film soundtrack from the selected comparison. The audio controls reach the full recording. **Portrait** swaps the still at the marked instant between the two original cameras. The selected thumbnail connects that picture to the study. For moving footage, use the [film render commands](catalog.md). Each rebuild offers the original for every mix that has its soundtrack, both views of each cue and the license. If a file goes missing, rebuild that film with `--film` and its key. The editable studies work independently. Move the originals folder aside and rebuild for a standalone study player.

The importer intercepts each renderer before encoding. It compares the cameras' stereo PCM at 48 kHz and saves the matching soundtrack once, plus lossless WebP stills at selected frames. Each film keeps its score, mix, artwork and clock at its pinned revision. The first film runs at 24 frames per second. Later films run at 48. The camera uses fonts on the render machine, so letterforms can vary. The earlier guitar and sliding bass use their historical revisions.

## Check a comparison

Switch from **Who answers first?** to **Did the hit land?** in Study loop. The new part starts on its own two-second clock. Choose **Window Seat**, move to bar 29 and change films again. The new part keeps bar 29 under it.

The times below are seconds on the original recording. Follow the [cue map](tape_references.py) for other scenes and alternate timing. The study isolates the affected notes with a quiet pulse, soft guitar or plain tone, and a kit for drum examples. The film supplies the original instrumentation, dynamics and backing.

| Decision | Moment to compare |
| --- | --- |
| Lists and loops | At 17.75 in One note early the saved player reaches F♯. At 31.75 it reaches E♯. The two rings meet on the downbeat at 32 in Two parts, one downbeat. |
| Queues and retries | At 12, 22 and 32 in One space left, listen for ABC, AB and BC. At 25.5 in Did the hit land? a retry leaves beat four free. |
| Admission and search | The late harmony admits the second voice at 40. In Where did the ending go? compare the split at 14 with overlap at 28. At 44 and 48 the search keeps the overlapping clips and changes how many reach the reranker. At 31 in Whose echo is it? the reply lands on D♭. |
| Scheduling and evaluation | The third player joins at 52 in Who gets the next beat? In Which take wins? the weights at 32, 36 and 44 change the winner. The study plays A then B. At 60 seconds A moves its C one eighth earlier and leads with 12 points against 11. Mutes affect the monitor mix. The totals compare the written notes. |
| Timing and effects | At 10 in What did the average hide? the third attack carries 240 ms. Compare Halo at 12 and 16 with Velvet at 13.5 and 18. The drum cut moves all four hits at 56 and 60. |
| Copies and revisions | At 45.5 and 48 in Which notes belong together? the two chords now differ. At 72 in Which change survives? both pitches land on beat five. The revised take at 72 in Who edited the old take? keeps the extra bass and pickup. |
| Clocks and ties | At 52.05 in Why did the drums drift? a late hit still leaves the next one at 52.5. At 61 in Which hit goes first? arrival order adds an echo 187.5 ms later. |
| Mixing and traversal | The chorus returns at 60. In Why did the second verse vanish? listen 3.75 seconds into each comparison for the second reader. In Why did the duet end early? preflight at 75 keeps the part silent. D arrives at 84 with a default accent. |

## Which parts can I change?

| Layer | What you can change | What stays fixed |
| --- | --- | --- |
| Comparison | Select a cue picture or decision, mute an attack and return to the same mix. | The label and code show the written input. Monitoring a subset leaves that input intact. |
| Film | Switch edition, camera or playback position. | The original stereo soundtrack and camera stills stay paired with their source revision. The synchronized ring animates the study. |
| Soundscape | Choose a destination, bar and voice. Compare the lifted part with the backing. | Each bar takes one pass of the phrase. The player adapts the pitches to the destination while keeping its original parts. |
| Python | Change the source data, operation or comparison in the study and regenerate the player. | The film keeps its original synthesis and full scene sequence in the linked source. |

## Change a study

Edit [the Python score](tape_parts.py) and rebuild. Each comparison stores the displayed expression, input choice and resulting attacks with millisecond offsets, MIDI pitch and optional gain. Zero selects the snare. The browser reads these records as data. The [transfer](transfer.py) converts time to sample offsets for each bar length. In the [player](web/tapes.js) each comparison shares its selection between the picture, code, phrase and lifted lane. The source links lead to the complete operations and original synthesis settings.

The adapted scores and cue artwork derive from **Audible Patterns by Driftframe Studios**, under the [Apache 2.0 license](reference/LICENSE). The local studies isolate passages, adapt voicing, and add interactive controls. The optional recordings use stereo 16-bit PCM and the pictures use selected frames from each renderer. Keep the credit, source references and license with copies. The optional build includes the license alongside the recordings.
