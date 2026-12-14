"""Inspect the score, preferences and eligible sources behind one recorded request."""

import argparse
import asyncio
import json
import sqlite3
from dataclasses import dataclass, field
from functools import lru_cache
from typing import TYPE_CHECKING

from .briefs import BRIEFS, EXAMPLES
from .library import Library, examples
from .orchestrator import Coordinator
from .search import search
from .session import ROOT
from .session_store import label, read, require_current, session
from .suggestion import Request, matches
from .tools import Grants
from .window_seat import harmony

if TYPE_CHECKING:
    from .hybrid import Ranked

RETRIEVAL = ("lexical", "hybrid")

# Bytes of compact UTF-8, including space for the answer. No tokenizer assumption.
RESULT_BYTES = 256
PREFERENCES = ("space", "motion")


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


@lru_cache(maxsize=1)
def written_sources():
    """The registry can play these exact arrangements from the written score."""
    return {p.id: p.digest for p in examples() if p.id.startswith("window-")}


@dataclass(frozen=True)
class Packet:
    request: Request
    project: str
    content: str
    omitted: tuple[str, ...]
    version: int
    access: Grants
    limit: int
    _scope: object = field(repr=False)
    preference: str | None = None
    retrieval: str = "lexical"
    ranking: tuple["Ranked", ...] = ()


class Selection:
    def __init__(
        self, db, library, project="window-seat", grants=Grants, *, retrieval="lexical"
    ):
        if retrieval not in RETRIEVAL:
            raise ValueError("Choose lexical or hybrid retrieval.")
        self.retrieval = retrieval
        self._scope = object()
        self._db, self._library, self.project, self.grants = (
            db,
            library,
            label(project),
            grants,
        )
        self._active = False
        db.execute("""CREATE TABLE IF NOT EXISTS preferences (
            project TEXT PRIMARY KEY, choice TEXT NOT NULL
        )""")

    # Revision numbers only have meaning inside their original stores.
    # Start another Selection to switch either store during a rehearsal.
    @property
    def db(self):
        return self._db

    @property
    def library(self):
        return self._library

    def save(self, choice):
        if choice not in PREFERENCES:
            raise ValueError("Choose space or motion.")
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO preferences VALUES (?,?)", (self.project, choice)
            )

    def forget(self):
        with self.db:
            self.db.execute("DELETE FROM preferences WHERE project=?", (self.project,))

    def preference(self):
        row = self.db.execute(
            "SELECT choice FROM preferences WHERE project=?", (self.project,)
        ).fetchone()
        return row[0] if row and row[0] in PREFERENCES else None

    def pack(self, request: Request, *, limit=1280):
        """Keep the score and allowed operation together. Spend the rest on evidence."""
        require_current(self.db, request.base)
        access = self.grants()
        operations = {"read_selection", "find_phrase", "answer", "preview"}
        if "plucks" not in access.tracks or not operations <= access.operations:
            raise ValueError("Choose a project with permission to preview the plucks.")
        part = read(self.db, request.base)[request.bar // 2]
        version = self.library.version
        payload = {
            "revision": request.base,
            "bars": [request.bar, request.bar + 1],
            "chords": [harmony(b)[0] for b in (request.bar, request.bar + 1)],
            "guitar": part.guitar,
            "plucks": part.plucks,
            "operation": "answer.v1",
            "target": "plucks only",
            "reply": {"source_bar": "one listed integer"},
            "brief": request.mood,
            "preference": self.preference(),
            "examples": [],
        }

        def fits():
            return len(compact(payload).encode()) + RESULT_BYTES <= limit

        if type(limit) is not int or limit > 4096 or not fits():
            raise ValueError("Allow space for the selected bars, locks and reply.")
        allowed = access.sources.intersection(matches(request))

        def playable(phrase):
            return (
                phrase.bar in allowed and written_sources().get(phrase.id) == phrase.digest
            )

        ranking = ()
        if self.retrieval == "hybrid":
            from .hybrid import rank

            hits = ranking = rank(
                self.library,
                self.project,
                request.mood,
                part.guitar,
                payload["preference"],
                playable,
            )
        else:
            hits = search(self.library, self.project, request.mood, include=playable)

        omitted = []
        for hit in hits:
            p = self.library.read(self.project, hit.id, hit.digest)
            if p is None:
                continue
            payload["examples"].append(
                {
                    "id": p.id,
                    "bar": p.bar,
                    "slots": p.slots,
                    "revision": p.revision,
                    "digest": p.digest,
                }
            )
            if not fits():
                payload["examples"].pop()
                omitted.append(hit.id)
        packet = Packet(
            request,
            self.project,
            compact(payload),
            tuple(omitted),
            version,
            access,
            limit,
            _scope=self._scope,
            preference=payload["preference"],
            retrieval=self.retrieval,
            ranking=ranking,
        )
        self.check(packet)
        return packet

    def check(self, packet: Packet) -> Grants:
        """Recheck the live scope on the session thread before using this packet."""
        require_current(self.db, packet.request.base)
        access = self.grants()
        if (
            packet._scope is not self._scope
            or packet.project != self.project
            or packet.retrieval != self.retrieval
            or access != packet.access
            or self.library.version != packet.version
            or self.preference() != packet.preference
        ):
            raise ValueError("Review the updated selection before continuing.")
        return access

    async def rehearse(self, packet: Packet, *, adapter=None, async_adapter=None):
        """Pass a checked copy to a worker. Recheck access through publication."""
        self.check(packet)
        if self.pack(packet.request, limit=packet.limit) != packet:
            raise ValueError("The selection changed. Inspect a fresh request.")
        content = json.loads(packet.content)
        examples = tuple(e["bar"] for e in content["examples"])

        def check():
            return self.check(packet)

        def reply(_):
            if adapter is not None:
                return adapter(json.loads(packet.content))
            if packet.retrieval == "hybrid":
                return compact({"source_bar": examples[0]})
            return arrange(content)

        async def respond(_, check_turn):
            return await async_adapter(json.loads(packet.content), check_turn)

        if self._active:
            raise ValueError("Finish or cancel the current take before previewing another.")
        self._active = True
        try:
            async with Coordinator(
                self.db,
                lookup=lambda _: examples,
                propose_raw=reply,
                grants=check,
                async_reply=respond if async_adapter else None,
            ) as owner:
                return await owner.run(packet.request)
        finally:
            self._active = False


def arrange(content):
    """Use the reference unless a preference favors fewer or more attacks."""
    examples = content["examples"]
    preference = content["preference"]
    if preference:
        pick = min if preference == "space" else max
        bar = pick(examples, key=lambda e: len(e["slots"]))["bar"]
    else:
        target = EXAMPLES[content["brief"]]
        bar = next((e["bar"] for e in examples if e["bar"] == target), examples[0]["bar"])
    return compact({"source_bar": bar})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mood", choices=BRIEFS)
    parser.add_argument("--retrieval", choices=RETRIEVAL, default="lexical")
    parser.add_argument("--bar", type=int, default=9)
    parser.add_argument("--base", type=int, required=True)
    parser.add_argument("--limit", type=int, default=1280, help="request and reply bytes")
    parser.add_argument("--preview", type=label, help="name a recorded preview")
    memory = parser.add_mutually_exclusive_group()
    memory.add_argument("--remember", choices=PREFERENCES)
    memory.add_argument("--forget", action="store_true")
    args = parser.parse_args()
    try:
        req = Request(args.preview or "inspect", args.base, args.bar, args.mood)
        with Library() as lib, session(ROOT / "history.sqlite3") as db:
            lib.rebuild(examples())
            selection = Selection(db, lib, retrieval=args.retrieval)
            require_current(db, req.base)
            if args.forget:
                selection.forget()
            if args.remember:
                selection.save(args.remember)
            packet = selection.pack(req, limit=args.limit)
            for i, hit in enumerate(packet.ranking, 1):
                print(
                    f"{i}. {hit.id} {hit.slots} · BM25 {hit.lexical or '–'} · "
                    f"vector {hit.vector or '–'} · fused {hit.fused} · {hit.reason}"
                )
            print(json.dumps(json.loads(packet.content), ensure_ascii=False, indent=2))
            print(
                f"{len(packet.content.encode())} bytes for context · {RESULT_BYTES} reserved for the reply"
            )
            if packet.omitted:
                print("Outside the budget", *packet.omitted)
            if args.preview:
                result = asyncio.run(selection.rehearse(packet))
                if not result.path:
                    parser.exit(1, result.reason + "\n")
                print(f"Recorded source bar {result.trace[-1].source_bar}")
                print(result.path.resolve().as_uri())
    except (sqlite3.Error, ValueError, OSError, RuntimeError) as error:
        parser.exit(1, f"Check the request. {error}\n")


if __name__ == "__main__":
    main()
