"""Check real phrase and mix jobs with synthetic scores. Run after building both images."""

import asyncio
from pathlib import Path
from time import perf_counter

from score import producer, sandbox, stdio
from score.context import Selection
from score.library import Library, examples
from score.session_store import session


async def compare(label, run):
    baseline = None
    for isolated in (False, True):
        started = perf_counter()
        result = await run(isolated)
        elapsed = (perf_counter() - started) * 1000
        if isolated and result != baseline:
            raise ValueError(f"Review the isolated {label} result.")
        baseline = result
        print(label, "isolated" if isolated else "native", round(elapsed), "ms")
    return baseline


async def check():
    with Library() as library, session(Path(":memory:")) as db:
        library.rebuild(examples())
        room = Selection(db, library, grants=lambda: stdio.READS)
        for bar in (89, 93):
            await compare(
                f"phrase {bar}",
                lambda isolated, b=bar: stdio.compare(room, b, isolated=isolated),
            )

        async with stdio.listener(room, isolated=True) as client:
            library.revoke("window-seat", "window-89")
            try:
                await client.phrase(89)
            except PermissionError:
                pass
            else:
                raise ValueError("The worker accepted a stale grant.")

    query = "call=036&reply=Ripple&arp=16-01213212"

    async def turn(isolated):
        async def review(_):
            return "groove"

        return await producer.produce(query, "space", isolated=isolated, listen=review)

    async def read(isolated):
        async with producer.mix_client(query, isolated=isolated) as client:
            return [
                await client.call("read_mix", {"arp": "Lift"}),
                await client.call(
                    "read_drop", {"bar": 8, "bars": 2, "finish": True, "approach": 69}
                ),
                await client.call(
                    "read_arrangement", {"tape": "loop", "intent": "transition"}
                ),
            ]

    result = await compare("reply and groove", turn)
    rows = await compare("arpeggio, drop and arrangement", read)
    if (
        result["tools"] != 3
        or result["answer_slots"] != [7]
        or rows[0]["written"]["arp"][0]["pitch"] != 66
        or [x["bar"] for x in rows[1]["passage"]] != [8, 1]
    ):
        raise ValueError("Review the notes and arrival against the written score.")

    entered = asyncio.Event()

    async def hold():
        async with sandbox.job("phrase"):
            entered.set()
            await asyncio.Event().wait()

    task = asyncio.create_task(hold())
    ready = asyncio.create_task(entered.wait())
    try:
        await asyncio.wait((ready, task), return_when=asyncio.FIRST_COMPLETED)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    finally:
        ready.cancel()
    if not entered.is_set():
        raise ValueError("Worker stopped before cancellation.")
    await sandbox.check("phrase")
    print(
        "Both WAVs and all five mix tools agree. Withdrawal, cancellation and retry passed."
    )


if __name__ == "__main__":
    try:
        asyncio.run(check())
    except sandbox.IsolationError as error:
        raise SystemExit(str(error)) from None
