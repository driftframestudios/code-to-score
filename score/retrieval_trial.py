"""Compare public phrase descriptions with the notes and rhythms checked locally."""

import argparse
import hashlib
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from math import ceil, isfinite
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns

from .inference.replies import read_object
from .library import Library, examples
from .ranking import CASES, Query, fuse, lexical, passages, structured, tokens
from .search import TextSearchUnavailable

LIMIT = 5
REPORT_BYTES = 64 * 1024
PROJECT = "studio"
METER = "4/4"
FAMILY = "phrase"
TRIALS = {
    **CASES,
    "anticipate": (
        Query("Start the lead just before the downbeat"),
        ("one-note-early:0-7",),
    ),
    "alone": (Query("Let a lone pluck hang in the air"), ("window-93:0-1",)),
    "wrong-meter": (Query("sparse single answer"), ()),
    "wrong-family": (Query("push two-step pickup"), ()),
}


def _entry(name, text):
    return {
        "id": name,
        "text": text,
        "meter": "6/8" if name == "wrong-meter" else METER,
        "family": "percussion" if name == "wrong-family" else FAMILY,
    }


def _fingerprint(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()[:32]


class Trial:
    """Only the reviewed catalog can supply text. Each ID binds a span to its source."""

    def __init__(self, library):
        self.library = library
        approved = (
            p
            for p in examples()
            if p.audience == "*"
            and p.rights in {"MIT", "Apache-2.0"}
            and library.read(PROJECT, p.id, p.digest)
        )
        self.rows = dict(passages(approved, context=True))
        self.lookup = {}
        docs = []
        for key, (phrase, slots, _, _) in self.rows.items():
            uid = _fingerprint([key, phrase.digest])
            self.lookup[uid] = key
            text = f"{phrase.summary} {phrase.sound} {phrase.operation}. "
            text += f"First attack at eighth {slots[0]}, last at {slots[-1]}."
            if 0 <= slots[0] and slots[-1] <= 4:
                text += " Leaves room after the midpoint."
            docs.append(_entry(uid, text))
        self.ids = {key: uid for uid, key in self.lookup.items()}
        self.questions = {k: _entry(k, q.text) for k, (q, _) in TRIALS.items()}
        self.public = {"documents": docs, "queries": list(self.questions.values())}
        self.generation = _fingerprint(self.public)

    def checked(self, name, ids):
        """Check a final eighth before returning a pickup. Both bars start on 1.

        >>> with Library() as db:
        ...     db.rebuild(examples())
        ...     trial = Trial(db)
        ...     candidates = [trial.ids["window-49:0-3"], trial.ids["window-57:0-4"]]
        ...     trial.checked("pickup", candidates)
        ...     db.revoke(PROJECT, "window-57")
        ...     trial.checked("pickup", candidates)
        ['window-57:0-4']
        []
        """
        request = self.questions[name]
        if request["meter"] != METER or request["family"] != FAMILY:
            return []
        query = TRIALS[name][0]
        matches = []
        for uid in dict.fromkeys(ids):
            key = self.lookup.get(uid)
            if key is None:
                continue
            source = self.rows[key][0]
            if self.library.read(PROJECT, source.id, source.digest):
                matches.append(key)
        if query.notes or query.edges or query.symbol:
            return list(structured({k: self.rows[k] for k in matches}, query))
        return matches


def read_results(path, generation):
    """Accept a bounded replay for exactly this catalog and these fixed queries."""
    with path.open("rb") as stream:
        raw = stream.read(REPORT_BYTES + 1)
    data = read_object(raw.decode(), limit=REPORT_BYTES)
    if data.get("generation") != generation:
        raise ValueError("Run the comparison again with the current public catalog.")
    rows = data.get("results")
    if not isinstance(rows, list) or not 1 <= len(rows) <= len(TRIALS) * 10:
        raise ValueError("Supply up to ten rounds of results.")
    grouped = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict) or not {"id", "ids", "ms"} <= row.keys():
            raise ValueError("Supply a result for each case.")
        name, ids, ms = row.get("id"), row.get("ids"), row.get("ms")
        if (
            not isinstance(name, str)
            or name not in TRIALS
            or not isinstance(ids, list)
            or len(ids) > LIMIT
            or any(not isinstance(uid, str) or not 1 <= len(uid) <= 64 for uid in ids)
            or type(ms) not in (int, float)
            or not 0 <= ms <= 3600000
            or not isfinite(ms)
        ):
            raise ValueError("Check the case, candidate IDs and elapsed milliseconds.")
        grouped[name].append((ids, ms))
    if grouped.keys() != TRIALS.keys() or len(set(map(len, grouped.values()))) != 1:
        raise ValueError("Run each query the same number of times, including misses.")
    return grouped


def _compare_case(trial, db, name, remote):
    query = TRIALS[name][0]

    def exact():
        return [trial.ids[k] for k in structured(trial.rows, query)][:LIMIT]

    def words():
        return lexical(db, tokens(query.text, ()), any_term=True)[:LIMIT]

    def hybrid(ids):
        # Keep an unknown ID from displacing a local candidate.
        return exact() or fuse(words(), (i for i in ids if i in trial.lookup))[:LIMIT]

    def score(rank, *args, prior_ms=0):
        start = perf_counter_ns()
        shown = trial.checked(name, rank(*args))
        return shown, prior_ms + (perf_counter_ns() - start) / 1e6

    for _ in range(3):
        yield "exact", score(exact)
        yield "bm25", score(words)
        yield "local", score(lambda: exact() or words())
    for ids, ms in remote:
        yield "vectorize", score(list, ids, prior_ms=ms)
        yield "hybrid", score(hybrid, ids, prior_ms=ms)


def _summary(runs):
    """Each case has equal weight. Score empty targets separately."""
    hits, first, empty, ms, orders, changes = [], [], [], [], {}, 0
    for name, samples in runs.items():
        expected = TRIALS[name][1]
        orders[name] = [shown for shown, _ in samples]
        for shown, latency in samples:
            ms.append(latency)
            if expected:
                first.append(bool(shown) and shown[0] in expected)
                hits.append(len(set(shown).intersection(expected)) / len(expected))
            else:
                empty.append(not shown)
        changes += len({tuple(shown) for shown, _ in samples}) > 1
    return {
        "first_hit_rate": round(mean(first), 4),
        "recall_at_5": round(mean(hits), 4),
        "empty_target_abstention": round(mean(empty), 4),
        "rounds": len(ms) // len(runs),
        "cases_with_different_rankings": changes if len(ms) > len(runs) else None,
        "median_ms": round(median(ms), 4),
        "p95_ms": round(sorted(ms)[ceil(0.95 * len(ms)) - 1], 4),
        "rankings": orders,
    }


def measure(trial, remote=None):
    """Run end-to-end local searches. Add reported remote time to local checks."""
    runs = defaultdict(lambda: defaultdict(list))
    with closing(sqlite3.connect(":memory:")) as db:
        try:
            db.execute("CREATE VIRTUAL TABLE phrases USING fts5(id UNINDEXED, body)")
        except sqlite3.OperationalError as error:
            raise TextSearchUnavailable(
                "Use SQLite with FTS5. See docs/setup.md."
            ) from error
        db.executemany(
            "INSERT INTO phrases VALUES (?, ?)",
            ((d["id"], d["text"]) for d in trial.public["documents"]),
        )
        for name in TRIALS:
            trials = remote[name] if remote else ()
            for route, sample in _compare_case(trial, db, name, trials):
                runs[route][name].append(sample)
    return {name: _summary(samples) for name, samples in runs.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    with Library() as library:
        library.rebuild(examples())
        trial = Trial(library)
        try:
            remote = read_results(args.results, trial.generation) if args.results else None
            metrics = measure(trial, remote)
        except (OSError, ValueError, TextSearchUnavailable) as error:
            parser.error(str(error))
        print(json.dumps(dict(trial.public, generation=trial.generation, metrics=metrics)))


if __name__ == "__main__":
    main()
