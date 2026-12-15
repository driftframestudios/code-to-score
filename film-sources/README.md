# Film sources

[Render one film or the complete set of soundtracks and cue pictures](../score/tapes.md#add-the-original-recordings-and-artwork) from this checkout. The everyday studio uses only NumPy. The optional film build installs the camera and media libraries in a separate uv environment.

Driftframe Studios wrote these Python files for [Audible Patterns](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/96c029a75800728fdcc8c503709299e085560ea6/audible-patterns) and its [movie clock and writer](https://github.com/driftframestudios/human-ai-systems-exemplars/tree/96c029a75800728fdcc8c503709299e085560ea6/collaboration/impact-map-visual-variants/movie). The copies retain the upstream [Apache 2.0 license](LICENSE). The files keep their original bytes. Code to Score supplies the [capture adapter](../score/tape_capture.py) separately.

[The index](pins.json) lists each revision’s files and SHA-256 digests. Identical files share a copy. The earlier guitar, artwork and sliding bass have separate files in `earlier/`. The renderer reconstructs one revision at a time in a temporary directory. Change the [study](../score/tape_parts.py) to try a new musical idea while keeping the recording available for comparison.

To play a film’s visual with your own rhythm, open the [Free Play gallery](../score/freeplay.md#play-the-drawings). The drawings follow your notes in the browser. Film rendering is optional.

## Refresh a film

Use a trusted local repository with the relevant Git objects for this maintainer step. Check the upstream license, notices and imports at the proposed commit. Update the [catalog](../score/catalog.py) or [historical take](../score/tape_references.py). Build into a fresh directory.

```sh
uv run --locked python -m score.film_sources ../human-ai-systems-exemplars rehearsals/candidate
git diff --no-index film-sources/pins.json rehearsals/candidate/pins.json
```

Review the changed files and their digests together. Replace the source files and index as a set, removing retired copies and retaining this guide and the LF checkout rule. Render the bundled version in a clean copy. For a direct comparison, run the same capture command in another copy with the upstream repository path after `--originals`. Compare both stereo channels around the changed cue, the preceding note and the two camera layouts. Use the same fonts and dependency versions when comparing picture bytes. Keep the generated media in `rehearsals/`.
