"""Find licensed score excerpts by ID, ordered notes, transposed motifs or words."""

import argparse
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from heapq import nsmallest
from itertools import islice
from pathlib import Path

from .chunks import MOTIF_CHUNKS, MOTIF_NOTES, pitch_match
from .library import MAX_NOTES, Library, Phrase, audition, examples
from .reference.lesson import RATE, STEP_SAMPLES, STEPS_PER_BAR

MAX_HITS = 3
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


@dataclass(frozen=True)
class Hit:
    """Reopen by digest. The half-open span counts notes within the phrase."""

    id: str
    digest: str
    reason: str
    rank: int
    start: int
    stop: int


class TextSearchUnavailable(RuntimeError):
    """The active SQLite build could not open a full-text index."""


def _words(phrases, query):
    # Bind the expression and quote its terms. MATCH has its own query language.
    words = re.findall(r"[^\W_]+", query)
    if not 1 <= len(words) <= 8:
        raise ValueError("Enter one to eight words or a Python identifier.")
    expression = " AND ".join(f'"{word}"' for word in words)
    with closing(sqlite3.connect(":memory:")) as index:
        try:
            index.execute("CREATE VIRTUAL TABLE cases_fts USING fts5(id UNINDEXED, body)")
        except sqlite3.OperationalError as error:
            raise TextSearchUnavailable(
                "Use SQLite with FTS5. See docs/setup.md#check-the-interpreter-and-search."
            ) from error
        index.executemany(
            "INSERT INTO cases_fts VALUES (?, ?)",
            ((p.id, f"{p.summary} {p.operation} {p.sound}") for p in phrases),
        )
        rows = index.execute(
            """SELECT id FROM cases_fts WHERE cases_fts MATCH ?
               ORDER BY bm25(cases_fts) ASC, id LIMIT ?""",
            (expression, MAX_HITS),
        ).fetchall()
    by_id = {p.id: p for p in phrases}
    for (id,) in rows:
        phrase = by_id[id]
        yield phrase, "Literal words · BM25", 0, len(phrase.notes)


def _notes(phrases, query):
    """Scan each source position once so a bar cut cannot hide an ending.

    >>> ending = next(p for p in examples() if p.id == "ending")
    >>> [start for _, _, start, _ in _notes([ending], "GBDE")]
    [6]
    >>> [start for _, _, start, _ in _notes([ending], "GBED")]
    [0]
    """
    if not re.fullmatch(r"[a-gA-G]+", query) or len(query) > MAX_NOTES:
        raise ValueError(f"Use one to {MAX_NOTES} natural notes, such as GBDE.")
    pattern = tuple(NATURAL[letter] for letter in query.upper())
    for phrase in phrases:
        pitches = tuple(note % 12 for note in phrase.notes)
        for start in range(len(pitches) - len(pattern) + 1):
            stop = start + len(pattern)
            if pitches[start:stop] == pattern:
                yield phrase, "Ordered pitch classes", start, stop


def motif_hits(eligible, query, chunks=MOTIF_CHUNKS):
    """Scan scoped phrases. Prefer the smallest shift, then source and offset."""
    fields = query.split()
    if len(fields) != MOTIF_NOTES or any(
        not re.fullmatch(r"[0-9]{2,3}", n) or not 24 <= int(n) <= 108 for n in fields
    ):
        raise ValueError("Use four MIDI notes from 24 to 108, such as 69 73 76 78.")
    target = tuple(map(int, fields))

    def candidates():
        for phrase in eligible:
            for start, stop in chunks.spans(len(phrase.notes)):
                notes = phrase.notes[start:stop]
                if pitch_match(notes, target, transpose=True):
                    yield phrase, start, stop

    def priority(hit):
        phrase, start, _ = hit
        return abs(phrase.notes[start] - target[0]), phrase.id, start

    for phrase, start, stop in nsmallest(MAX_HITS, candidates(), key=priority):
        shift = phrase.notes[start] - target[0]
        yield phrase, f"Source pitch shift {shift:+d} semitones", start, stop


def _direct(phrases, query):
    for phrase in phrases:
        if phrase.id == query:
            yield phrase, "Exact source ID", 0, len(phrase.notes)


ROUTES = {"text": _words, "notes": _notes, "motif": motif_hits, "id": _direct}


def search(
    lib: Library, project: str, query: str, mode="text", limit=MAX_HITS, *, include=None
) -> tuple[Hit, ...]:
    """Scope the corpus before measuring relevance, including BM25 statistics."""
    if type(limit) is not int or not 1 <= limit <= MAX_HITS:
        raise ValueError(f"Choose between one and {MAX_HITS} matches.")
    if mode not in ROUTES:
        raise ValueError("Choose text, notes, motif or id.")
    if not isinstance(query, str) or len(query) > 120 or not query.strip():
        raise ValueError("Supply a search up to 120 characters long.")
    eligible = lib.eligible(project)
    if include is not None:
        eligible = tuple(phrase for phrase in eligible if include(phrase))
    matches = ROUTES[mode](eligible, query.strip())
    return tuple(
        Hit(phrase.id, phrase.digest, reason, rank, start, stop)
        for rank, (phrase, reason, start, stop) in enumerate(islice(matches, limit), 1)
    )


def _position(phrase: Phrase, index):
    bar, slot = divmod(phrase.onset(index), STEPS_PER_BAR)
    return f"bar {bar + 1} eighth {slot}"


def main():
    from .export import publish, wav

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--mode", choices=tuple(ROUTES), default="text")
    parser.add_argument(
        "--play",
        type=int,
        choices=range(1, MAX_HITS + 1),
        help="Write the chosen rank to a local WAV.",
    )
    args = parser.parse_args()
    with Library() as lib:
        lib.rebuild(examples())
        try:
            hits = search(lib, "studio", args.query, mode=args.mode)
        except TextSearchUnavailable as error:
            parser.error(f"{error} For a direct search, choose --mode id or --mode notes.")
        except ValueError as error:
            parser.error(str(error))
        if not hits:
            print("No matching phrase. Try offbeat, pop or --mode notes GBDE.")
        for hit in hits:
            phrase = lib.read("studio", hit.id, hit.digest)
            if not phrase:
                print(f"{hit.rank}. Choose a current reference.")
                continue
            first = _position(phrase, hit.start)
            last = _position(phrase, hit.stop - 1)
            print(f"{hit.rank}. {hit.id} · {hit.reason} · {first} to {last}")
            print(phrase.operation, phrase.summary, phrase.sound, sep=" · ")
            print(phrase.source)
            if hit.rank == args.play:
                origin, audio = audition(phrase, hit.start, hit.stop)
                file = Path(f"rehearsals/{phrase.id}-{hit.start}-{hit.stop}.wav")
                publish(file, wav(audio))
                print(
                    f"Open {file}. Listen at {(phrase.onset(hit.start) - origin) * STEP_SAMPLES / RATE:g} s."
                )
                print(phrase.contrast)
        if args.play and args.play > len(hits):
            parser.error("Choose an available rank to export a take.")


if __name__ == "__main__":
    main()
