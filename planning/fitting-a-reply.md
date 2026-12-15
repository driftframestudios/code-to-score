# Keep the rhythm and tune the answer

In bar two of the Velvet Hours verse, a rising Silk reply proposes **58, 62, 65, 69, 70** in MIDI notes. The band is playing A♯ minor seventh. The second note puts a major third against the band's minor third. The fourth note sits one semitone below the last note.

| Reply notes | Pitches in that bar | Listen for |
| --- | --- | --- |
| Explore | 58, 62, 65, 69, 70 | The original proposal, including both tensions |
| Stay close | 58, 61, 65, 68, 70 | Both notes settle into the chord |
| Resolve by step | 58, 61, 65, 69, 70 | The third fits the band. The last two notes still climb by a semitone. |

All three play the same five slots. Compare them on the same take in **Arrangement → Three directions**. Choose **Reply** to keep the backing. **Band + reply** fits the new keys, bass and answer around the existing hook. A backing change made later leaves a kept reply as you heard it. Choose Reply again to fit the new accompaniment.

## Seven ways to approach the problem

| Approach | What it buys | Where it falls short |
| --- | --- | --- |
| Snap to a scale | Seven allowed pitch classes in a named mode | A note can be in key and rub against the current chord. Original includes borrowed harmony. |
| Follow the current chord | A concrete target on every bar, including inversions and sevenths | Rounding each attack separately can flatten a rising pair to one pitch. |
| Minimize motion across a phrase | Keep the contour and minimize the sum of squared semitone shifts | The cheapest path can move a note that already fits to keep a neighbor distinct. |
| Allow a short approach | A little tension has a specific place to land | A delayed echo can carry across a chord change. This rule applies to attacks. |
| Rank rendered alternatives | Listening can catch beating between sustained notes or a clash with a moving hook | Rendering several full mixes costs time and memory. A roughness score captures only part of what listeners like. |
| Ask Clef to choose a style | A phrase such as “outside until the chorus” could choose a bounded policy | A classifier would need labeled examples, a deadline and a fallback. The musician can already choose directly. |
| Retrieve examples with Vectorize | Search a larger collection for reviewed voicings by mood, meter and cadence | Similarity depends on the representation. A retrieved example still needs transposition and a local pitch check. |

[Seventh chords](https://openmusictheory.github.io/triads.html) and [how embellishing tones approach and leave a chord](https://musictheory.pugetsound.edu/mt21c/NonChordTonesIntroduction.html) inform the targets. [Harrison and Pearce on voice leading](https://www.marcus-pearce.com/assets/papers/HarrisonPearce2020-MP.pdf) discuss distance alongside other musical factors. Their [review of consonance](https://pubmed.ncbi.nlm.nih.gov/31868392/) describes interference, harmonicity and familiarity. The thresholds below are choices for this instrument. A listener can prefer the original.

## What runs when you play

1. The Worker or local model chooses groove, lead, contour, transition, accent and color. The browser validates that choice and makes two seeded alternatives. The same pitch control works with Shuffle parts.
2. Resolve the target separately for each clip. Read the written chord and bass root, or the saved loop's transposed mode and progression. For a reply over a changed backing, use the saved backing harmony. A subsequent drum edit leaves this choice alone.
3. Generate the original pitch sequence first. Order the distinct pitches in a bar. Assign them to strictly increasing chord pitches in MIDI 53–86. For a source pitch x and target y, the cost is (x − y)² plus the cheapest earlier assignment below y. Store the running minimum and predecessor. Backtrack once, then restore the original sequence. With d distinct source pitches and p eligible targets this step uses O(d × p) time and space. At most six attacks occur per bar. An already fitting phrase passes through.
4. **Resolve by step** can retain one original interior note per bar. It must sit one semitone from the chord, fall on an odd slot of the eight-slot reply grid and lead to a chord tone one or two semitones away within two slots. Keep both adjacent directions. The grid divides each bar into eight, including on a 6/8 tape.
5. Keep the fit on the saved change. Legacy files and Explore omit it. The strict v0.4.0 reader accepts the original format. Open fitted files in a player with Reply notes. The provider receives the same request either way.

## Hear the pickup land

Switchback starts its Verse on D♯ minor. Shifting a major brass call down three semitones puts its third on G. The incoming band needs F♯. A fitted band moves that note one more semitone and keeps the root, fifth and beat. The reverse glass swell still ends at its anchor. A change to Reply or Drums alone keeps the band’s tuning. Explore and legacy bands keep the original transposition.

## Measure before adding a service

Run these at the repository root. The optional comparison reads the v0.4.0 tag. Omit `--compare` in a shallow clone without that tag.

```sh
uv run --locked node tools/pitch-study.mjs --compare
uv run --locked node tools/pitch-study.mjs --compare --keys
```

The first pass covers 232 written bars and seven eight-bar progressions in five mode settings, each with three chord colors. The second pass covers the progressions in all twelve keys separately. Both use House, Silk, rise, seed 42, pads 1, 4 and 7, dry reply only. A conflict is a third or seventh one semitone from its counterpart in the chord, relative to the supplied root. Inversions can make that proxy less informative.

| Test | Attacks per take | Explore conflicts | Stay close | Resolve by step |
| --- | ---: | ---: | ---: | ---: |
| Tapes and loops | 7,296 | 1,224 | 0 | 115 |
| Loops in twelve keys | 47,880 | 8,090 | 0 | 808 |

In the first pass Resolve by step left 5,249 pitches alone, moved 1,615 by a semitone, 420 by two and 12 by three. Explore matched the earlier player. In both passes the attack frames, stereo gains, voice and within-bar direction stayed fixed. The study substitutes short impulses to read the renderer's scheduled notes. These counts describe the fixed grid. They measure neither provider frequency nor musical preference.

[Cloudflare decision models](https://developers.cloudflare.com/workers-ai/concepts/decision-models/) can select from a fixed set. [Vectorize filters](https://developers.cloudflare.com/vectorize/reference/metadata-filtering/) can narrow a search before ranking, and [distance depends on the embedding](https://developers.cloudflare.com/vectorize/best-practices/create-indexes/). Our [earlier trial](listen-before-routing.md) measured transition choices and passage retrieval. Neither task measures intonation. For this bounded catalog the score already contains the pitches. Keep the correction in the browser with zero extra requests. Before adding another service, compare blind takes across meters, styles, borrowed chords and held echoes, then measure listener choice, added delay and calls per kept take.
