# Make a take with a musician

Start with the rhythm, the part the musician wants to keep and the kind of change they want to hear. Return something they can play and undo.

| Task | Start here | Return |
| --- | --- | --- |
| Run a local studio | [Setup](README.md#run-the-studio-locally) and [model choices](docs/local-models.md) | The printed loopback address and the active provider |
| Answer a rhythm | [Free Play MCP](score/stdio.md#try-another-free-play-arrangement) | The original link, a comparison link and the first changed pad |
| Change a section | [Arrangement](score/freeplay.md#arrangement) and [song files](planning/song.schema.json) | A preview with its lead-in, scope and linked repeats |
| Compare runs | [Evaluation guide](EVALS.md) | The result, timing and any limits on what you checked |
| Modify the player | [Agent instructions](AGENTS.md) and [runbooks](runbooks/README.md) | A focused change with a reproducible check |

## Choose the smallest intervention

For a new rhythm against an existing band, call `read_mix` and `compare_replies`. A call of `036` means pads 1, 4 and 7. The default offbeat reply plays pads 2, 6 and 8. Space plays pad 8 alone. Both share the original band. If only one gap remains, offer a different contour through `try_arrangement` or ask which pad to free.

Use the musician’s approved mix query. Keep their free text, local paths, credentials and recordings private. Check the client’s provider before sharing any music. The mix server returns links. A saved Window Seat take uses [separate permissions](score/stdio.md). Leave the decision to keep a take with the musician.

Name the source of each suggestion. Quick mix reads keywords. A connected provider can choose a plan. The browser schedules the notes and builds the two companion takes in Arrangement. Describe fixture checks, live inference, rendered audio and listening separately.
