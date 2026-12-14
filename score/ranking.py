"""Run a fixed, offline comparison on the reviewed score excerpts."""

import hashlib
import json
import re
import sqlite3
import tracemalloc
from contextlib import closing
from dataclasses import asdict, dataclass
from math import fsum
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from .compare import comparison
from .export import publish
from .library import Library, examples
from .search import MAX_HITS
from .session_store import ORIGINAL
from .suggestion import Request, propose

MODEL = "phrase-tfidf-svd-v1"
DIMENSIONS = 6
REPEATS = 31


@dataclass(frozen=True)
class Query:
    text: str
    symbol: str = ""
    notes: tuple[int, ...] = ()
    transpose: bool = False
    edges: tuple[int, int] | None = None


# Freeze requests and judgments independently of the rankers. Positions are
# half-open note offsets. All variants of each song stay on the evaluation side.
CASES = {
    "symbol": (Query("take.pop()", symbol="pop"), ("one-note-early:0-7",)),
    "boundary": (Query("G B D E", notes=(67, 71, 74, 76)), ("ending:6-10",)),
    "permutation": (Query("G B E D", notes=(67, 71, 76, 74)), ("ending:0-4",)),
    "repeats": (Query("B E D B", notes=(71, 76, 74, 71)), ("ending:1-5",)),
    "new-key": (
        Query("A C♯ E F♯", notes=(69, 73, 76, 78), transpose=True),
        ("ending:6-10",),
    ),
    "paraphrase": (
        Query("leave room for the second half"),
        ("window-89:0-2", "window-93:0-1"),
    ),
    "literal": (Query("sparse single answer"), ("window-93:0-1",)),
    "pickup": (Query("push two-step answer", edges=(1, 7)), ("window-57:0-4",)),
    "unknown": (Query("bowed cello glissando"), ()),
    "absent-order": (Query("B D E B", notes=(71, 74, 76, 71)), ()),
}


def fuse(*routes):
    """Give an occurrence one vote per route, even across overlapping windows.

    >>> fuse(("bar49", "bar49", "bar57"), ("bar57",))
    ['bar57', 'bar49']
    >>> fuse(("bar57",), ("bar49",))
    ['bar49', 'bar57']
    """
    votes = {}
    for route in routes:
        for rank, key in enumerate(dict.fromkeys(route), 1):
            votes.setdefault(key, []).append(1 / (60 + rank))
    return sorted(votes, key=lambda key: (-fsum(votes[key]), key))


def tokens(text, notes):
    terms = re.findall(r"[^\W_]+", text.casefold())
    return terms + [f"m{n}" for n in notes]


def passages(eligible, context):
    """Index a source occurrence once. Scan the ending across the bar lines."""
    for p in eligible:
        starts = range(len(p.notes) - 3) if p.id == "ending" else (0,)
        for start in starts:
            stop = start + 4 if p.id == "ending" else len(p.notes)
            notes = p.notes[start:stop]
            slots = p.slots[start:stop]
            text = f"{p.operation} {p.summary}"
            if context:
                text += f" {p.sound} entry {slots[0]} last {slots[-1]}"
                if 0 <= slots[0] and slots[-1] <= 4:
                    text += " room after the midpoint"
            yield f"{p.id}:{start}-{stop}", (p, slots, notes, tokens(text, notes))


def structured(rows, q):
    for key, (p, slots, notes, _) in rows.items():
        if q.symbol:
            match = q.symbol in tokens(p.operation, ())
        elif q.edges:
            match = (slots[0], slots[-1]) == q.edges
        elif q.notes and len(notes) == len(q.notes):
            shift = notes[0] - q.notes[0] if q.transpose else 0
            match = all(a + shift == b for a, b in zip(q.notes, notes, strict=True))
        else:
            continue
        if match:
            yield key


def unit(x):
    norm = np.linalg.norm(x, axis=-1, keepdims=True)
    return np.divide(x, norm, out=np.zeros_like(x), where=norm > 1e-10)


class Projection:
    """Fit on the authorized documents. Apply the same transform to each query."""

    def __init__(self, rows):
        self.keys = list(rows)
        docs = [terms for _, _, _, terms in rows.values()]
        words = sorted({word for terms in docs for word in terms})
        self.columns = {word: i for i, word in enumerate(words)}
        counts = np.stack([self.count(terms) for terms in docs])
        self.idf = 1 + np.log((1 + len(rows)) / (1 + (counts > 0).sum(axis=0)))
        matrix = unit(counts * self.idf)
        _, _, axes = np.linalg.svd(matrix, full_matrices=False)
        self.axes = axes[:DIMENSIONS].T.copy()
        self.vectors = unit(matrix @ self.axes)

    def count(self, terms):
        counts = np.zeros(len(self.columns))
        for word in terms:
            if word in self.columns:
                counts[self.columns[word]] += 1
        return counts

    def rank(self, terms):
        vector = unit((self.count(terms) * self.idf) @ self.axes)
        scores = np.round(self.vectors @ vector, 10)
        ranked = sorted(zip(self.keys, scores, strict=True), key=lambda x: (-x[1], x[0]))
        return [key for key, score in ranked if score > 0]


def lexical(db, terms, *, any_term=False):
    operator = " OR " if any_term else " AND "
    match = operator.join(f'"{t}"' for t in terms)
    return [
        row[0]
        for row in db.execute(
            "SELECT id FROM phrases WHERE phrases MATCH ? ORDER BY bm25(phrases), id",
            (match,),
        )
    ]


def measure(run):
    """Measure warm calls separately from a single allocation probe."""
    ranked = run()
    times = []
    for _ in range(REPEATS):
        start = perf_counter_ns()
        run()
        times.append(perf_counter_ns() - start)
    tracemalloc.start()
    try:
        run()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return ranked, {
        "p50_us": round(float(np.percentile(times, 50)) / 1000, 1),
        "p95_us": round(float(np.percentile(times, 95)) / 1000, 1),
        "peak_traced_bytes": peak,
    }


def evaluate(db, rows, model, query, expected):
    terms = tokens("" if query.notes else query.text, query.notes)

    def hybrid():
        return fuse(lexical(db, terms), model.rank(terms), structured(rows, query))

    def checked():
        shortlist = hybrid()[:MAX_HITS]
        if query.symbol or query.notes or query.edges:
            return list(structured({key: rows[key] for key in shortlist}, query))
        return shortlist

    routes = {
        "lexical": lambda: lexical(db, terms),
        "any_term": lambda: lexical(db, terms, any_term=True),
        "structured": lambda: list(structured(rows, query)),
        "vector": lambda: model.rank(terms),
        "fusion": hybrid,
        "checked": checked,
    }
    results = {}
    for name, run in routes.items():
        ranked, cost = measure(run)
        shown = ranked[:MAX_HITS]
        results[name] = {
            "shown": shown,
            "first_rank": next((i for i, k in enumerate(ranked, 1) if k in expected), None),
            "recall_at_3": len(set(shown).intersection(expected)) / len(expected)
            if expected
            else None,
            "abstained": not ranked,
            **cost,
        }
    return results


def benchmark(eligible, context):
    start = perf_counter_ns()
    rows = dict(passages(eligible, context))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE phrases USING fts5(id UNINDEXED, body)")
        db.executemany(
            "INSERT INTO phrases VALUES (?, ?)",
            ((key, " ".join(item[-1])) for key, item in rows.items()),
        )
        db.commit()
        projected = perf_counter_ns()
        model = Projection(rows)
        finish = perf_counter_ns()
        signature = [
            MODEL,
            context,
            DIMENSIONS,
            [(k, p.digest, t) for k, (p, _, _, t) in rows.items()],
        ]
        page_count, size = db.execute(
            "SELECT page_count, page_size FROM pragma_page_count, pragma_page_size"
        ).fetchone()
        return {
            "generation": hashlib.sha256(json.dumps(signature).encode()).hexdigest(),
            "passage_and_fts_us": round((projected - start) / 1000),
            "vector_build_us": round((finish - projected) / 1000),
            "fts_bytes": page_count * size,
            "vector_bytes": model.vectors.nbytes,
            "projection_bytes": model.axes.nbytes + model.idf.nbytes,
            "queries": {
                case: evaluate(db, rows, model, q, expected)
                for case, (q, expected) in CASES.items()
            },
        }


def pickup(lib, eligible, ranked):
    """Reopen a complete candidate through the grant and original score."""
    if not ranked["shown"]:
        raise ValueError("The ranking abstained. Review the pickup before comparing it.")
    key = ranked["shown"][0]
    p = dict(passages(eligible, False))[key][0]
    current = lib.read("studio", p.id, p.digest)
    if not current or current.id != f"window-{p.bar}":
        raise ValueError("Reopen a current Window Seat bar.")
    take = propose(
        Request("rank", 0, 9, "push"),
        ORIGINAL,
        (p.bar,),
        json.dumps({"source_bar": p.bar}),
    )
    slots = take.score[4].plucks
    if slots != current.slots:
        raise ValueError("Rebuild the library from the current score.")
    return {"source": key, "bar": p.bar, "slots": slots, "pickup": 7 in slots}


def main():
    with Library() as lib:
        lib.rebuild(examples())
        eligible = lib.eligible("studio")
        spans = set(dict(passages(eligible, False)))
        for query, expected in CASES.values():
            if not spans.issuperset(expected):
                raise ValueError(f"Review the eligible references for {query.text}.")
        report = {
            "model": MODEL,
            "dimensions": DIMENSIONS,
            "metric": "cosine, L2-normalized float64",
            "numpy": np.__version__,
            "sqlite": sqlite3.sqlite_version,
            "eligible": {p.id: p.digest for p in eligible},
            "repeats": REPEATS,
            "cases": {
                case: {"query": asdict(q), "relevant": expected}
                for case, (q, expected) in CASES.items()
            },
            "plain": benchmark(eligible, False),
            "context": benchmark(eligible, True),
        }
        ranked = report["context"]["queries"]["pickup"]
        offers = {
            route: pickup(lib, eligible, ranked[route]) for route in ("fusion", "checked")
        }
        report["proposals"] = offers
        folder = Path("rehearsals/ranking")
        publish(
            folder / "listen.wav",
            comparison(offers["fusion"]["slots"], offers["checked"]["slots"]),
        )
        publish(folder / "report.json", json.dumps(report, indent=2).encode())
    print(f"Open {folder}/listen.wav and compare the last eighth at 1.75 s and 10.25 s.")
    print(f"Then inspect {folder}/report.json.")


if __name__ == "__main__":
    main()
