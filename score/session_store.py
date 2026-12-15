"""Local Window Seat receipts. A named proposal becomes a revision in one write."""

import json
import re
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

from .window_seat import LENGTH, Rhythm, rhythm

Score = tuple[Rhythm, ...]
ORIGINAL = tuple(rhythm(bar) for bar in range(1, LENGTH + 1, 2))
TRACKS = ("guitar", "plucks")


def label(value: str) -> str:
    if not re.fullmatch("[a-z][a-z0-9-]{0,39}", value):
        raise ValueError(
            "Use a lowercase name beginning with a letter, up to 40 characters."
        )
    return value


def change(score: Score, bar: int, track: str, slots: tuple[int, ...]) -> Score:
    """Replace one voice on one pair. Slots count eighths from zero.

    >>> take = change(ORIGINAL, 9, "plucks", (1, 4))
    >>> take[4].plucks, ORIGINAL[4].plucks, take[5] == ORIGINAL[5]
    ((1, 4), (1, 4, 7), True)
    """
    if type(bar) is not int or bar not in range(1, LENGTH, 2) or track not in TRACKS:
        raise ValueError(
            f"Choose guitar or plucks and an odd start bar from 1 to {LENGTH - 1}."
        )
    if type(slots) is not tuple or len(slots) > 8:
        raise ValueError("Choose up to eight distinct eighths.")
    i = bar // 2
    pair = replace(score[i], **{track: slots})
    return (*score[:i], pair, *score[i + 1 :])


@dataclass(frozen=True)
class Proposal:
    name: str
    base: int
    author: str
    score: Score
    restored: int | None = None

    def __post_init__(self):
        label(self.name)
        label(self.author)
        if type(self.base) is not int or self.base < 0:
            raise ValueError("Choose a whole base revision from status.")
        if (
            type(self.score) is not tuple
            or len(self.score) != len(ORIGINAL)
            or not all(isinstance(pair, Rhythm) for pair in self.score)
        ):
            raise ValueError("Use the full Window Seat arrangement.")


@contextmanager
def session(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        db.execute(
            """CREATE TABLE IF NOT EXISTS takes (
               name TEXT PRIMARY KEY, base INTEGER NOT NULL, author TEXT NOT NULL,
               score TEXT NOT NULL, restored INTEGER,
               revision INTEGER UNIQUE, editor TEXT,
               CHECK ((revision IS NULL) = (editor IS NULL))
            )"""
        )
        yield db


def head(db) -> int:
    return db.execute("SELECT coalesce(max(revision), 0) FROM takes").fetchone()[0]


def require_current(db, base: int):
    latest = head(db)
    if base != latest:
        raise ValueError(f"Reopen revision {latest} and preview with --base {latest}.")


def read(db, revision: int) -> Score:
    if type(revision) is not int or not 0 <= revision <= 2**63 - 1:
        raise ValueError("Choose a valid revision from status.")
    if revision == 0:
        return ORIGINAL
    row = db.execute("SELECT score FROM takes WHERE revision = ?", (revision,)).fetchone()
    if row is None:
        raise ValueError("Choose an accepted revision from status.")
    score = tuple(Rhythm(tuple(g), tuple(p), rule) for g, p, rule in json.loads(row[0]))
    if len(score) != len(ORIGINAL):
        raise ValueError("Check the stored Window Seat revision before replay.")
    return score


@contextmanager
def stage(db, offer: Proposal, *, exclusive=False, create_only=False):
    """Reserve one name during publication. A failed write rolls the reservation back."""
    payload = json.dumps([(r.guitar, r.plucks, r.branch) for r in offer.score])
    values = (offer.base, offer.author, payload, offer.restored)
    with db:
        db.execute("BEGIN EXCLUSIVE" if exclusive else "BEGIN IMMEDIATE")
        require_current(db, offer.base)
        before = read(db, offer.base)
        if offer.restored is not None:
            if offer.score != read(db, offer.restored) or offer.score == before:
                raise ValueError("Choose a different accepted revision for recovery.")
        else:
            edited = [(a, b) for a, b in zip(before, offer.score, strict=True) if a != b]
            if len(edited) != 1:
                raise ValueError("Choose one pair for this proposal.")
            a, b = edited[0]
            if a.branch != b.branch or (a.guitar != b.guitar and a.plucks != b.plucks):
                raise ValueError("Change only guitar or plucks.")
        old = db.execute(
            "SELECT base, author, score, restored FROM takes WHERE name = ?", (offer.name,)
        ).fetchone()
        if old is None:
            db.execute(
                "INSERT INTO takes (name, base, author, score, restored) VALUES (?,?,?,?,?)",
                (offer.name, *values),
            )
        elif create_only or tuple(old) != values:
            raise ValueError("This name identifies another proposal. Choose a new name.")
        yield


def keep(db, name: str, base: int, editor: str) -> int:
    """Recover the original receipt before comparing a retry with the latest revision."""
    label(editor)
    if type(base) is not int or base < 0:
        raise ValueError("Choose a whole base revision from status.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM takes WHERE name = ?", (label(name),)).fetchone()
        if row is None:
            raise ValueError("Preview this proposal first.")
        if row["base"] != base or row["editor"] not in (None, editor):
            raise ValueError("Check the proposal name, original base and editor in status.")
        if row["revision"] is not None:
            return row["revision"]
        require_current(db, base)
        db.execute(
            "UPDATE takes SET revision = ?, editor = ? WHERE name = ?",
            (base + 1, editor, name),
        )
        return base + 1
