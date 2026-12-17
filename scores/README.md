# Arrange a piece from named phrases

Compose a timed score from reusable phrases. The compiler follows the Composite pattern. A phrase can play on its own, follow another phrase or play alongside it. From the repository root, first print the ordered note events, then render the whole song with its backing.

```sh
uv run --locked python -m score.compose scores/night-train.json --trace
uv run --locked python -m score.compose scores/night-train.json
```

Open **rehearsals/night-train.wav**. The guitar calls at the opening. The first glass pluck answers at 2.25 seconds, an eighth after bar two starts. At eight seconds the same parts play together. In the [editable score](night-train.json), `platform` plays the two parts in sequence. `duet` starts them on the same beat.

The commands here read the composer format for named phrases. To edit a song in the browser mixer, [open an Arrangement song file](../score/freeplay.md#arrangement). That format stores clips, playing order and track levels.

## Change the signal order

Listen at 18 seconds (bar 10) and 22 seconds (bar 12). Both bars start with the `answer` motif. In bar 10 a gate removes the echo. In bar 12 the first pluck leaves the gate and generates an echo on step four.

```json
{
  "closed": {"gate": {"echo": "answer", "after": 3}, "before": 4},
  "open": {"echo": {"gate": "answer", "before": 4}, "after": 3}
}
```

Copy the score to **rehearsals/alternate.json**. In `tunnel`, replace the first `closed` with `open`. Render the copy and compare those bars again. The change reaches both uses of `tunnel`. To change just one occurrence, give the variation a new name and use it only there.

```sh
uv run --locked python -m score.compose rehearsals/alternate.json
```

## Write a score

Use a UTF-8 JSON object with `parts`, `form` and `backing`. **parts** names expressions, **form** selects or combines them, and **backing** supplies one style per bar. Choose `bare` for just the authored parts, `warm` for syncopation and `half` for half-time. The backing owns the bass and runs through a four-bar progression in F♯ major. The clock counts eighths from zero, at 120 quarter notes per minute in 4/4.

| Expression | Result |
| --- | --- |
| `{"play":"tide","voice":"guitar","transpose":-12}` | Play a [named motif](../score/motifs.md) using guitar, glass or keys. Optional transposition moves all pitches in semitones within the motif’s range. |
| `{"then":["call","answer"]}` | Start each phrase after the previous one ends. Lengths add. |
| `{"together":["call","answer"]}` | Keep simultaneous attacks. The longest part sets the length. |
| `{"repeat":"duet","times":2}` | Play the phrase twice. Each use retains its own timing. |
| `{"gate":"answer","before":4}` | Keep attacks before step four. Earlier notes can ring out. |
| `{"echo":"answer","after":3}` | Repeat each attack once at 45% gain three eighths later, within the original passage. |

The [compiler](../score/compose.py) walks the form as a tree of operations. Named references can share a phrase. A reference back to a current ancestor would create a cycle. One traversal produces the same ordered attacks for the trace and the [stereo mixer](../score/accompaniment.py). Tied events keep their written order. The trace gives absolute eighths, MIDI pitches, voice and gain for the authored parts. The backing is listed by bar.

### Check limits before rendering

Use up to 64 bars and 2,048 authored attacks. The compiler limits input to 64 KiB, nesting to 32 levels and expansion to 4,096 visited expressions. It rejects an oversized arrangement before allocating the audio buffer. A failed render leaves an earlier WAV available.

## Arrange with a coding agent

Give the agent a target, a part it may change and a sound to preserve. For example, “Keep the guitar, tempo and bass. Let the glass echo once more in the first half of each tunnel. Return both versions for review.”

1. Start from the written score and save the variant under a fresh name in `rehearsals/`. Preserve the source revision with the local copy.
2. Read the two traces. In this example, changing the shared phrase adds glass MIDI 73 at absolute eighths 76 and 108, with gain 0.45. The guitar entries and backing should agree. Divide the eighth number by four for seconds at this tempo.
3. Render the whole piece and the alternative to separate files. Compare the extra attacks at 19 and 27 seconds and check the return of the keys. Give the musician both paths and a description of the exact difference.
4. For a larger score, assign named parts on the same clock. Assemble each section with `then` and `together`. Give one contributor the backing. Check the combined trace for unexpected overlaps before rendering.

A coding agent can write the arrangement as data and run the renderer. The [local model route](../planning/local-reply.md) currently selects a rhythm for Window Seat. Treat its suggestions as separate previews. The musician decides which parts to bring into a composition.

[Work with a coding agent](../AGENTS.md) · [Studio overview](../README.md)
