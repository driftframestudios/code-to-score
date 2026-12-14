# Audition one request at a time

Use the coordinator to try a rhythm while the accepted take keeps playing. Start with an unused name and the revision reported by the [session](session.md). A fresh session starts at revision 0.

```sh
uv run --locked python -m score.session status
uv run --locked python -m score.session render --revision 0
uv run --locked python -m score.orchestrator quiet sparse --base 0 --bar 9
```

Open the two WAV files. At 17.75 and 19.75 seconds, listen for the space after the second glass pluck. This recorded answer borrows the rhythm at bar 89 for bars 9–10. The guitar and backing play their written parts. Choose `push` for a pickup or `together` to double the guitar. Give each new take its own name.

## Stop or switch a request

Use Ctrl+C in the terminal. To hear the original again, reopen the first WAV at 16 seconds. If a take finished just before the interruption, check session status. A finished preview is a proposal. [Only the editor can keep it](session.md#keep-a-reviewed-take). If the editor loses the receipt, repeating the same approved command recovers the original revision.

Within a Python session, use one `Coordinator` per playing lane. Start a new `run` to replace an in-flight request, or call `cancel()` on the same event loop to stop it. Each outcome names the stage where it stopped. Follow the request ID to distinguish overlapping work. The first selection stays in its own trace.

```python
import asyncio
from score.orchestrator import Coordinator
from score.session import ROOT
from score.session_store import head, session
from score.suggestion import Request


async def try_another():
    with session(ROOT / "history.sqlite3") as db:
        async with Coordinator(db) as owner:
            revision = head(db)
            first = Request("space", revision, 9, "sparse")
            second = Request("pickup", revision, 11, "push")
            pending = asyncio.create_task(owner.run(first))
            await asyncio.sleep(0)
            result = await owner.run(second)
            print((await pending).status, result.status, result.path)


asyncio.run(try_another())
```

## Trace a decision

The [coordinator](orchestrator.py) checks the selection and searches approved phrases. It requests a recorded answer, sends the answer through the [tool registry](tools.md), renders the preview and hands the WAV to the local session. The session rechecks the revision and grants before replacing the preview file. The browser instrument has its own playback controls.

- **One selection.** A newer generation cancels the old turn. The host checks the generation, revision, grants and deadline before and after each worker. A stopped worker can finish in the background. Its result stays outside the project.
- **Two workers.** Lookup and rendering share the pool with one proposal slot. Waiting for a slot spends review time. A running job holds its slot until it finishes. Closing the coordinator waits for trusted Python functions to return. A live provider needs its own transport limits.
- **Cancellable handoff.** A worker writes the WAV to a temporary file. If another session holds the write lock, the coordinator waits in short intervals within the same deadline. You can still switch or cancel. The host rechecks the turn before moving the file into place. Use a dedicated session connection while the coordinator is open.
- **One repair.** The default review window lasts 45 seconds and allows up to five worker calls. Each search, proposal, render and WAV handoff costs one call. A rejected candidate can get one more proposal. A repeated answer or a second rejection ends the turn.
- **Local evidence.** The trace records the stage, elapsed seconds, base revision, target bar and outcome. A validated reply adds its source bar. Replay with the same score revision, brief and recorded answer to compare the stage sequence and heard notes. Each attempt gets a fresh ID and timings. Keep recordings and local observations in the project’s ignored rehearsal folder.

[Project map](../README.md) · [Agent design](../planning/agent.md)
