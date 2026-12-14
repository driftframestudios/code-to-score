# Find a film and rehearse its central change

Run the first command for the film list. Choose the key at the left to see the original Python operation, sound, picture and render choices. Use `--json` to pass these references to another program as data.

```sh
uv run --locked python -m score.catalog
uv run --locked python -m score.catalog lesson
uv run --locked python -m score.catalog order --json
uv run --locked python -m score.catalog breakbeat
```

## What plays here

| Film key | Open a local comparison | Return to the reference |
| --- | --- | --- |
| `lesson` | [One note early](reference/README.md) uses the original list and mix. Pause on frames 425 and 426. The dot moves from C♯ to F♯ one eighth before the next bar. | **Bring the note back** restores E♯ on the last eighth. |
| `duet` | [Window Seat](README.md) uses the two independent conditions in a new arrangement. Move the plucks onto the guitar and try `elif`. | **Restore original** previews the written pair. The film uses a shorter arrangement. |
| `space` | [One space left](queue.md) adapts waiting and dropping. The study adds cancellation, stack and priority comparisons. | Select **Wait**. The original cassette also demonstrates evicting the oldest call. |

The [transfer queue](https://github.com/driftframestudios/code-to-score/issues/38) tracks the remaining instruments and differences from these three films. Keep the original recording and the local arrangement labeled separately. [Why did the duet end early?](https://github.com/driftframestudios/human-ai-systems-exemplars/pull/1138) uses a review revision. Confirm the accepted source and rights before importing it.

## Transfer another tape

1. Use the **revision** from the [catalog](catalog.py) in a separate checkout of Audible Patterns. The **upstream** commands run inside its `audible-patterns` directory with the environment in that revision’s README. Use a fresh output directory for each comparison. A flag such as `--plain` selects the stripped arrangement only where the renderer supports it.
2. Follow the operation to the music and picture. Record the original inputs and keep a copy. In **order**, Halo spans two bars of 4/4 per scene. Velvet spans three of 6/8. Both use 250 ms eighths. Check the 460 ms attack at 12 and 16 seconds in Halo or 13.5 and 18 seconds in Velvet. In **breakbeat**, follow the change through all four returns at 56 and 60 seconds.
3. Replay the original and one edit. Inspect the first changed attack, a neighbor and the recovery with sound and silently. Compare the [handoff cues](reference/README.md#compare-the-film-and-the-player) in both film layouts. Preserve the original clock and sound when the interaction changes the camera. Render the original inputs again to recover the starting take.
4. Add a local command only when a musician can hear the comparison. Document what remains for the transfer owner. Keep film masters upstream. Retain the applicable license, credit and modification notes for every copied file. The pinned trees carry a root Apache 2.0 license. At review, the root and film directories had no separate NOTICE. Check again at each new revision and check third-party assets separately.

The first film uses its own 24 fps camera. The two-ring film sets up its own 48 fps writer. Later films share [paired rendering](https://github.com/driftframestudios/human-ai-systems-exemplars/blob/66c659122313516f1e2eeba712c43409f60e1ced/audible-patterns/render_pair.py). Verify the common clock once per renderer change, then check each tape’s distinct event. The [source map](../planning/pilots.md#transfer-a-family-at-a-time) links the instrument drawings, textures, alternate guitar and bass, and shared arrangements.

[Studio overview](../README.md)
