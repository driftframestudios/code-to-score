# Develop Code to Score

Run the [local studio](../README.md#run-the-studio-locally) first. Each command builds a file, then exits. After changing Python, CSS or JavaScript, run the command again and reload its output. Keep another filename for a comparison you want to preserve.

## Follow a note through the code

| Change | Start here | Verify |
| --- | --- | --- |
| A list operation or lesson cue | [Original lesson](../score/reference/lesson.py) → [transcript](../score/rehearsal.py) → [player](../score/web/lesson.js) | Compare the last offbeat and the next downbeat in the [cue table](../score/reference/README.md#compare-the-film-and-the-player). |
| A section or a shared beat | [Song and conditions](../score/window_seat.py) → [band](../score/band.py) → [arrangement](../score/arrangement.py) | Listen to the two voices separately and together. Keep the chord change and drums in time. |
| A control or the playhead | [Studio](../score/web/studio.js) → [transport](../score/web/transport.js) | Move a ring, cross a bar boundary and undo. The next pair should keep its own rhythm. |
| An output format | [Command](../score/__main__.py) → [file writer](../score/export.py) | Open the new file and repeat after interrupting a replacement. |
| A producer waiting for space | [Queue decisions](../score/queue_study.py) → [sound](../score/queue_music.py) → [player](../score/web/queue.js) | Compare Cancel and Drop newest. Inspect the reason for the same silence. |
| A song built from phrases | [Motifs](../score/motifs.py) → [score compiler](../score/compose.py) → [mixer](../score/accompaniment.py) | Move one echo and compare the ordered trace and stereo render. |
| An accepted Window Seat rhythm | [Session commands](../score/session.py) → [SQLite transactions](../score/session_store.py) | Retry a keep after reopening. Check that you get the original revision. |
| A queued edit | [Sample boundaries](../score/clock.py) → [browser transport](../score/web/transport.js) | [Pause Seven mid-bar](transport.md) with an edit queued. Resume should finish that same bar before the edit enters. |
| A missing example | [Library](../score/library.py) → [ranking](../score/search.py) → [request](../score/context.py) | Withdraw a source. Inspect the next request and its remaining references. |
| A stopped request | [Tool permissions](../score/tools.md) → [coordinator](../score/orchestrator.py) → [note trace](../score/trace.md) | Cancel while the writer is busy. Check session status and the files that reached the listener. |
| A saved suggestion | [Selected context](../score/context.py) → [gateway](../score/gateway.py) → [review queue](../score/orchestrator.py) | [Check the pinned model](../score/gateway.md) and replay a [cancelled request](../tests/test_gateway.py). |
| A browser suggestion | [Retriever and receiver](../answer.py) → [instrument](../score/web/studio.js) | Compare a fixed proposal with the original. Replay the wrong-source case in the [receiver tests](../tests/test_reply.py). |

Python supplies both the displayed condition and the outcomes for each combination of guitar and pluck membership. JavaScript reads those outcomes and schedules samples on the browser audio clock. The tuple fields accept slot numbers as data. The Python renderer produces a reference mix for comparison.

## Check a change

```sh
uv run --locked python -m unittest discover -s tests
```

The base environment runs the score checks. Use the [receiver command](../planning/local-reply.md#check-the-receiver) to include the optional LangChain checks. Those tests use synthetic replies. For browser code, [type-check the JavaScript](../score/README.md#review-a-change) and try the changed interaction on a narrow screen and a wide one.

## Local playback and recovery

- **First run** — Run from the folder containing [pyproject.toml](../pyproject.toml) and [uv.lock](../uv.lock). If automatic Python downloads are disabled, install Python 3.12 and run `uv sync --locked`. With the environment prepared, add `--offline` after `uv run` to use cached packages.
- **Page opens as text** — Open the generated HTML under `rehearsals/` directly in your browser. Files in [score/web](../score/web) are templates that need the generated score and player.
- **Sound stops** — Return to the player tab, check the output device and press **Resume** or **Play**. To inspect timing silently, run `uv run --locked python -m score --trace`.
- **Model unavailable** — The regular player runs independently. [Try the fixed reply](../planning/local-reply.md#hear-the-example-first) to inspect the proposed edit.
- **Export interrupted** — Check the destination and available space. The writer stages a complete file beside its destination before replacement. Repeat with a new filename to compare takes.

When you add a playable area, update the [area table](../README.md#find-your-way-around), put its detailed instructions beside the implementation and verify the command in a fresh checkout.

[Project overview](../README.md) · [Agent rehearsal](../AGENTS.md) · [Contribution steps](../CONTRIBUTING.md)
