"""Audition a recorded rhythm with one active selection and a bounded worker pool."""

import argparse
import asyncio
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from secrets import token_hex
from time import monotonic

from . import suggestion
from .export import publish
from .inference.replies import check_size
from .session_store import Proposal, head, session
from .tools import Answer, Grants, Tools

REASONS = {
    "ready": "Listen to the preview beside the accepted take.",
    "cancelled": "Stopped at your request. The accepted take stays available.",
    "superseded": "A newer request owns the selection.",
    "stale": "The arrangement changed. Reopen the current revision.",
    "deadline": "The review window ended. Try the phrase again.",
    "repeated": "The same answer came back twice. Try a different rhythm.",
    "exhausted": "The work budget ran out. Start a fresh preview.",
    "failed": "Check the local worker and rehearsal folder before trying again.",
}

REJECTIONS = {
    "selection": "Choose an editable pair of plucks.",
    "retrieval": "Choose a brief with an available source.",
    "proposal": "Reopen the project to check the current grants.",
    "validation": "Choose an eligible rhythm that changes the selected plucks.",
    "preview": "Check the plucks grant and the local renderer.",
    "handoff": "Check the current grants and choose a fresh take name.",
}


@dataclass(frozen=True, slots=True)
class Event:
    request_id: str
    generation: int
    base: int
    bar: int
    stage: str
    elapsed: float
    status: str
    source_bar: int | None = None


@dataclass(frozen=True, slots=True)
class Outcome:
    status: str
    stage: str
    reason: str
    trace: tuple[Event, ...]
    proposal: Proposal | None = None
    path: Path | None = None


class _Stop(Exception):
    """An expected end of a turn, with a safe reason code."""


class Coordinator:
    """Use one coordinator per playing lane, on the session's event loop."""

    def __init__(
        self,
        db,
        *,
        lookup=suggestion.matches,
        propose_raw=suggestion.recorded,
        async_reply=None,
        render=suggestion.render,
        publish=None,
        create_only=False,
        grants=Grants,
        record=lambda event: None,
        clock=monotonic,
    ):
        self.db = db
        self.lookup, self.propose_raw, self.render = lookup, propose_raw, render
        self.async_reply = async_reply
        self.publish = None if publish is suggestion.publish_preview else publish
        self.create_only = create_only
        self.grants, self.record, self.clock = grants, record, clock
        self.generation = 0
        self._active = None
        self._jobs = set()
        self._slots = asyncio.Semaphore(2)
        self._provider = asyncio.Semaphore(1)

    async def __aenter__(self):
        self._pool = ThreadPoolExecutor(max_workers=2)
        # The coordinator owns this connection while open. Yield on contention.
        self._timeout = self.db.execute("PRAGMA busy_timeout").fetchone()[0]
        self.db.execute("PRAGMA busy_timeout = 0")
        return self

    async def __aexit__(self, *_):
        self.cancel()
        if self._active:
            await asyncio.gather(self._active, return_exceptions=True)
        await asyncio.gather(*self._jobs, return_exceptions=True)
        self._pool.shutdown()
        self.db.execute(f"PRAGMA busy_timeout = {self._timeout}")

    def cancel(self):
        if self._active:
            self._active.cancel()

    async def _work(self, turn, job, *, provider=False, cleanup=None):
        """Hold actual capacity until a worker returns, including after cancellation."""
        if provider:
            await self._provider.acquire()
        try:
            await self._slots.acquire()
            try:
                turn.check()
                future = asyncio.get_running_loop().run_in_executor(self._pool, job)
            except BaseException:
                self._slots.release()
                raise
        except BaseException:
            if provider:
                self._provider.release()
            raise

        def finished(done):
            self._jobs.discard(done)
            self._slots.release()
            if provider:
                self._provider.release()
            if not done.cancelled():
                done.exception()  # A detached worker can still fail.

        self._jobs.add(future)
        future.add_done_callback(finished)
        try:
            result = await asyncio.shield(future)
        except asyncio.CancelledError:
            if cleanup is not None:
                future.add_done_callback(lambda _: cleanup())
            raise
        except TimeoutError:
            raise
        except Exception:  # noqa: BLE001 — protect the listener from raw provider output
            turn.check()
            raise _Stop("failed") from None
        turn.check()
        return result

    async def run(self, request: suggestion.Request, *, seconds=45, budget=5) -> Outcome:
        if type(request) is not suggestion.Request:
            raise ValueError("Select the target pair first.")
        if type(seconds) not in (float, int) or not 0 < seconds <= 45:
            raise ValueError("Choose a positive review window up to 45 seconds.")
        if type(budget) is not int or not 1 <= budget <= 5:
            raise ValueError("Allow one to five worker calls.")
        self.cancel()
        self.generation += 1
        turn = _Turn(self, request, seconds, budget)
        task = self._active = asyncio.create_task(turn.preview())
        try:
            proposal, path = await task
        except asyncio.CancelledError:
            if asyncio.current_task().cancelling():
                raise
            status = "cancelled" if turn.generation == self.generation else "superseded"
        except _Stop as stop:
            status = str(stop)
        except TimeoutError:
            status = "deadline"
        except ValueError:
            status = "stale" if head(self.db) != request.base else "rejected"
        except (OSError, sqlite3.Error):
            status = "failed"
        else:
            return turn.finish("ready", proposal, path)
        finally:
            if self._active is task:
                self._active = None
        return turn.finish(status)


class _Turn:
    def __init__(self, owner, request, seconds, budget):
        self.owner, self.request, self.budget = owner, request, budget
        self.request_id, self.generation = token_hex(8), owner.generation
        self.start = owner.clock()
        self.deadline = self.start + seconds
        self.stage, self.source, self.trace = "selection", None, []
        self.access = None

    def emit(self, status):
        event = Event(
            self.request_id,
            self.generation,
            self.request.base,
            self.request.bar,
            self.stage,
            self.owner.clock() - self.start,
            status,
            self.source,
        )
        self.trace.append(event)
        # Diagnostics stay separate from the decision to play this take.
        with suppress(Exception):
            self.owner.record(event)

    def finish(self, status, proposal=None, path=None):
        self.emit(status)
        reason = REJECTIONS[self.stage] if status == "rejected" else REASONS[status]
        return Outcome(status, self.stage, reason, tuple(self.trace), proposal, path)

    def check(self):
        if self.generation != self.owner.generation:
            raise _Stop("superseded")
        if asyncio.current_task().cancelling():
            raise asyncio.CancelledError
        if self.owner.clock() >= self.deadline:
            raise TimeoutError
        if head(self.owner.db) != self.request.base:
            raise _Stop("stale")
        if self.access is not None and self.owner.grants() != self.access:
            raise _Stop("rejected")

    def enter(self, stage):
        self.stage = stage
        self.emit("started")
        self.check()
        if stage in ("retrieval", "proposal", "preview", "handoff"):
            if not self.budget:
                raise _Stop("exhausted")
            self.budget -= 1

    async def answer(self, tools):
        previous = None
        for attempt in (1, 2):
            self.enter("proposal")
            if "answer" not in self.access.operations:
                raise _Stop("rejected")
            if self.owner.async_reply is None:
                reply = await self.owner._work(
                    self, partial(self.owner.propose_raw, self.request), provider=True
                )
            else:
                # Keep async I/O on the turn task so Stop reaches the socket.
                try:
                    reply = await self.owner.async_reply(self.request, self.check)
                except Exception:
                    # The score owner can distinguish a revoked grant from an SDK failure.
                    self.check()
                    raise
            self.enter("validation")
            answer = reply if type(reply) is Answer else Answer(reply)
            raw = answer.raw
            if answer.finish != "stop" or type(raw) is not str:
                raise _Stop("rejected")
            check_size(raw)
            try:
                # Preserve duplicate fields and distinguish arrays from objects.
                key = ("json", repr(json.loads(raw, object_pairs_hook=tuple)))
            except ValueError:
                key = ("invalid", raw.strip())
            if previous == key:
                raise _Stop("repeated")
            previous = key
            try:
                draft = await tools.call("answer", answer)
            except ValueError:
                self.check()
                if attempt == 2:
                    raise
            else:
                self.source = suggestion.source(self.request, tools.found, raw)
                return draft

    async def preview(self):
        owner = self.owner
        async with asyncio.timeout(self.deadline - owner.clock()):
            self.enter("selection")
            tools = Tools(
                owner.db,
                self.request,
                deadline=self.deadline,
                grants=owner.grants,
                lookup=owner.lookup,
                render=owner.render,
                work=partial(owner._work, self),
                clock=owner.clock,
            )
            self.access = tools.access
            await tools.call("read_selection")
            self.enter("retrieval")
            if not await tools.call("find_phrase"):
                raise _Stop("rejected")
            draft = await self.answer(tools)
            self.enter("preview")
            rendered = await tools.call("preview")
            self.enter("handoff")

            def check():
                self.check()
                tools.check_preview()

            path = await self.handoff(draft, rendered, check)
            return draft, path

    async def handoff(self, draft, rendered, check):
        owner = self.owner
        if owner.publish is not None:  # In-memory evidence sink for controlled replays.
            await asyncio.sleep(0)
            check()
            return owner.publish(owner.db, draft, rendered, check)

        temp = suggestion.ROOT / f".{self.request_id}.partial"
        cleanup = partial(temp.unlink, missing_ok=True)
        try:
            await owner._work(self, partial(publish, temp, rendered), cleanup=cleanup)
            while True:
                check()
                try:
                    return suggestion.publish_preview(
                        owner.db,
                        draft,
                        rendered,
                        check,
                        prepared=temp,
                        create_only=owner.create_only,
                    )
                except sqlite3.OperationalError as exc:
                    if getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_BUSY:
                        raise
                    await asyncio.sleep(0.02)
        finally:
            cleanup()


async def _audition(request):
    def progress(event):
        if event.status == "started":
            print(f"{event.request_id} · bars {event.bar}–{event.bar + 1} · {event.stage}")

    with session(suggestion.ROOT / "history.sqlite3") as db:
        async with Coordinator(db, record=progress) as owner:
            return await owner.run(request)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("mood", choices=suggestion.BRIEFS)
    parser.add_argument("--base", type=int, required=True)
    parser.add_argument("--bar", type=int, default=9)
    args = parser.parse_args()
    try:
        request = suggestion.Request(args.name, args.base, args.bar, args.mood)
        result = asyncio.run(_audition(request))
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.exit(1, f"Check the local rehearsal. {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Stopped. Check session status before trying again.\n")
    print(
        f"Original · uv run --locked python -m score.session render --revision {request.base}"
    )
    if result.path is None:
        parser.exit(1, f"{result.stage} · {result.status} · {result.reason}\n")
    print(f"Recorded bar {result.trace[-1].source_bar} · {result.reason}")
    print(result.path.resolve().as_uri())


if __name__ == "__main__":
    main()
