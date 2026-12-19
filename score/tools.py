"""Run a small set of reviewed musical operations against one Window Seat selection."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import partial
from math import isfinite
from time import monotonic
from types import MappingProxyType

from . import suggestion
from .briefs import SOURCES
from .inference.protocol import Refusal
from .inference.replies import RESULT_BYTES, check_size
from .motifs import BOOK, Motif, pick
from .session_store import Proposal, change, read, require_current
from .window_seat import BAR, LENGTH, rhythm


@dataclass(frozen=True, slots=True)
class Transpose:
    motif: str
    semitones: int
    copies: int = 1
    track: str = "plucks"


@dataclass(frozen=True, slots=True)
class Answer:
    raw: str
    finish: str = "stop"


@dataclass(frozen=True, slots=True)
class Tool:
    effect: str
    argument: type
    result: type
    limit: int
    seconds: float
    handler: Callable
    track: str = "plucks"
    version: int = 1


def _transpose(move):
    phrase = pick(move.motif, move.semitones)
    return replace(phrase, slots=phrase.slots * move.copies)


def _selection(pair):
    return pair.plucks


TOOLS = MappingProxyType(
    {
        "read_selection": Tool("read", type(None), tuple, 8, 1, _selection),
        "find_phrase": Tool("read", type(None), tuple, 2, 4, suggestion.matches),
        "transpose": Tool("sketch", Transpose, Motif, 8, 1, _transpose),
        "answer": Tool("draft", Answer, Proposal, RESULT_BYTES, 1, suggestion.propose),
        "preview": Tool(
            "listen", type(None), bytes, LENGTH * BAR * 4 + 44, 30, suggestion.render
        ),
    }
)


@dataclass(frozen=True, slots=True)
class Grants:
    """Snapshot the host's permissions so a later edit cannot change the first read.

    >>> allowed = {89, 93}
    >>> before = Grants(sources=allowed)
    >>> allowed.remove(89)
    >>> 89 in before.sources, 89 in Grants(sources=allowed).sources
    (True, False)
    """

    operations: set[str] | frozenset[str] = frozenset(TOOLS)
    tracks: set[str] | frozenset[str] = frozenset({"plucks"})
    sources: set[int] | frozenset[int] = frozenset(SOURCES)

    def __post_init__(self):
        for field, kind in (("operations", str), ("tracks", str), ("sources", int)):
            values = getattr(self, field)
            if type(values) not in (set, frozenset):
                raise ValueError(f"Provide a set of granted {field}.")
            snapshot = frozenset(values)
            if any(type(value) is not kind for value in snapshot):
                raise ValueError(f"Check the granted {field}.")
            object.__setattr__(self, field, snapshot)


def _check_move(move, tool):
    if move.track != tool.track:
        raise ValueError("Choose the editable plucks track.")
    if type(move.motif) is not str or len(move.motif) > 40 or move.motif not in BOOK:
        raise ValueError("Select a named studio motif.")
    if type(move.semitones) is not int or abs(move.semitones) > 12:
        raise ValueError("Transpose by whole semitones within one octave.")
    if type(move.copies) is not int or not 1 <= move.copies <= 2:
        raise ValueError("Keep the sketch inside the two selected bars.")
    motif = BOOK[move.motif]
    count = sum(map(len, motif.slots))
    if count * move.copies > tool.limit or len(motif.slots) * move.copies > 16:
        raise ValueError("Reduce the phrase to eight attacks across two bars.")
    if any(
        not motif.low <= n + move.semitones <= motif.high
        for chord in motif.slots
        for n in chord
    ):
        raise ValueError("Choose a shift within the motif's pitch range.")


class GrantDenied(ValueError):
    """The current project no longer allows this tool or track."""


class Tools:
    """One host-owned selection. A worker receives immutable data, never the database."""

    def __init__(
        self,
        db,
        request: suggestion.Request,
        *,
        deadline,
        grants=Grants,
        lookup=suggestion.matches,
        render=suggestion.render,
        work=asyncio.to_thread,
        clock=monotonic,
    ):
        if type(request) is not suggestion.Request:
            raise ValueError("Start from a selected pair in Window Seat.")
        if not isfinite(deadline):
            raise ValueError("Choose a finite review window.")
        self.db, self.request, self.deadline = db, request, deadline
        self.grants, self.access = grants, grants()
        self.work, self.clock = work, clock
        self._registry = dict(TOOLS)
        self._registry["find_phrase"] = replace(TOOLS["find_phrase"], handler=lookup)
        self._registry["preview"] = replace(TOOLS["preview"], handler=render)
        self.found: tuple[int, ...] = ()
        self.draft: Proposal | None = None
        self._busy = False

    def _authorize(self, name, tool, expires):
        if self.clock() >= expires:
            raise TimeoutError("Choose a fresh review window.")
        access = self.grants()
        if (
            access != self.access
            or name not in access.operations
            or tool.track not in access.tracks
        ):
            raise GrantDenied("Choose an operation enabled for plucks in this project.")
        require_current(self.db, self.request.base)

    def check_preview(self):
        """Check the same project and grants again at the handoff."""
        self._authorize("preview", self._registry["preview"], self.deadline)

    async def call(self, name: str, argument=None, *, version=1):
        """Check the request before dispatch and discard expired or stale work."""
        tool = self._registry.get(name) if type(name) is str else None
        if tool is None or type(version) is not int or version != tool.version:
            raise ValueError("Choose a current operation from the tool list.")
        if self._busy or type(argument) is not tool.argument:
            raise ValueError("Send one operation at a time using its declared input type.")
        expires = min(self.deadline, self.clock() + tool.seconds)
        self._authorize(name, tool, expires)
        req = self.request
        score = read(self.db, req.base)
        if name == "read_selection":
            args = (score[req.bar // 2],)
        elif name == "find_phrase":
            self.found, self.draft = (), None
            args = (req,)
        elif name == "transpose":
            _check_move(argument, tool)
            args = (argument,)
        elif name == "answer":
            self.draft = None
            raw = argument.raw
            if argument.finish != "stop":
                raise Refusal.INCOMPLETE.error()
            check_size(raw, limit=tool.limit)
            source = suggestion.source(req, self.found, raw)
            args = (req, score, self.found, raw)
        else:
            if self.draft is None:
                raise ValueError("Prepare an answer for this selection first.")
            args = (self.draft,)

        self._authorize(name, tool, expires)
        self._busy = True
        try:
            if name in ("find_phrase", "preview"):
                async with asyncio.timeout(expires - self.clock()):
                    result = await self.work(partial(tool.handler, *args))
            else:
                result = tool.handler(*args)
        finally:
            self._busy = False
        self._authorize(name, tool, expires)
        if type(result) is not tool.result:
            raise ValueError("Check the result type for this tool.")
        if name == "read_selection" and len(result) > tool.limit:
            raise ValueError("Choose up to eight distinct eighths.")
        if name == "find_phrase":
            allowed = suggestion.matches(req)
            if (
                len(result) > tool.limit
                or any(type(i) is not int or i not in allowed for i in result)
                or len(set(result)) != len(result)
            ):
                raise ValueError("Use distinct results from the approved collection.")
            self.found = tuple(i for i in result if i in self.access.sources)
            return self.found
        elif name == "answer":
            if (
                result.name != req.name
                or result.base != req.base
                or result.restored is not None
            ):
                raise ValueError("Use the current request and revision.")
            slots = rhythm(source).plucks
            if result.score != change(score, req.bar, "plucks", slots):
                raise ValueError("Keep the edit on the selected pair of plucks.")
            self.draft = result
        elif name == "preview" and (
            len(result) != tool.limit or result[:4] != b"RIFF" or result[8:12] != b"WAVE"
        ):
            raise ValueError("Return one complete Window Seat WAV.")
        return result


def main():
    for name, tool in TOOLS.items():
        argument = "selection" if tool.argument is type(None) else tool.argument.__name__
        print(
            f"{name} v{tool.version} · {tool.effect} · {tool.track} · "
            f"{argument} → {tool.result.__name__} · {tool.seconds:g}s"
        )


if __name__ == "__main__":
    main()
