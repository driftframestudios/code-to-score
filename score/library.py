"""Keep a reviewed phrase, its Python operation and its timing together."""

import hashlib
import json
import re
import sqlite3
from dataclasses import asdict, dataclass

from .catalog import COLLECTION, HANDOFF, ROOT
from .reference.lesson import STEPS_PER_BAR, plan
from .window_seat import harmony, rhythm

WINDOW = "dd7282d0a61f2e4ef099de6c75a6aba617acf23e16f85afd7c8ce7c3c317c512"
STUDIO = "https://github.com/driftframestudios/code-to-score/blob"
FORMAT = "phrase-v1/4-4-eighths/fts5-unicode61/no-embeddings"
MAX_PHRASES = 128
MAX_NOTES = 32
LABELS = {
    49: "push two-step displaced answer",
    57: "push two-step pickup",
    65: "together unison",
    73: "together extra pickups",
    89: "sparse early offbeat answer",
    93: "sparse single answer",
}


def _slug(value):
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9-]{0,39}", value):
        raise ValueError("Use a short lowercase name starting with a letter.")
    return value


@dataclass(frozen=True)
class Phrase:
    """Slots are eighths relative to the downbeat of the labeled bar.

    >>> pickup = next(p for p in examples() if p.id == "one-note-early")
    >>> pickup.bar, pickup.slots[0], pickup.onset(0)
    (10, -1, 71)
    """

    id: str
    revision: str
    source: str
    operation: str
    summary: str
    contrast: str
    sound: str
    bar: int
    slots: tuple[int, ...]
    notes: tuple[int, ...]
    rights: str
    neighbors: tuple[tuple[int, int], ...] = ()
    owner: str = "Driftframe Studios"
    audience: str = "*"

    def __post_init__(self):
        _slug(self.id)
        if self.audience != "*":
            _slug(self.audience)
        if self.rights not in ("MIT", "Apache-2.0", "project") or (
            self.rights == "project" and self.audience == "*"
        ):
            raise ValueError(
                "Check reuse terms and give project music a specific audience."
            )
        for text in (
            self.revision,
            self.source,
            self.operation,
            self.summary,
            self.contrast,
            self.sound,
            self.owner,
            self.rights,
        ):
            if (
                not isinstance(text, str)
                or not text.strip()
                or len(text) > 512
                or not text.isprintable()
            ):
                raise ValueError("Supply a short description for every source field.")
        if type(self.bar) is not int or not 1 <= self.bar <= 9999:
            raise ValueError("Use a one-based bar number up to 9999.")
        if (
            type(self.slots) is not tuple
            or type(self.notes) is not tuple
            or not 1 <= len(self.notes) == len(self.slots) <= MAX_NOTES
            or type(self.neighbors) is not tuple
            or len(self.neighbors) > 24
        ):
            raise ValueError("Pair each phrase attack with a pitch and limit the context.")
        events = (*zip(self.slots, self.notes), *self.neighbors)
        for event in events:
            if type(event) is not tuple or len(event) != 2:
                raise ValueError("Use an eighth and a pitch for each neighboring attack.")
            slot, note = event
            if (
                type(slot) is not int
                or not -8 <= slot < 32
                or (self.bar == 1 and slot < 0)
                or type(note) is not int
                or not 24 <= note <= 108
            ):
                raise ValueError(
                    "Place attacks near the labeled bar with MIDI pitches 24–108."
                )
        if tuple(sorted(self.slots)) != self.slots or len(
            {slot for slot, _ in events}
        ) != len(events):
            raise ValueError("Use ordered attacks with one note per eighth.")

    def onset(self, index):
        return (self.bar - 1) * STEPS_PER_BAR + self.slots[index]

    @property
    def payload(self):
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

    @property
    def digest(self):
        return hashlib.sha256(self.payload.encode()).hexdigest()


def _window(bar, label):
    chord, _, _, pitches = harmony(bar)
    slots = rhythm(bar).plucks
    neighbors = tuple(
        (offset * STEPS_PER_BAR + slot, pitch)
        for offset in (-1, 1)
        for slot, pitch in zip(rhythm(bar + offset).plucks, harmony(bar + offset)[3])
    )
    return Phrase(
        f"window-{bar}",
        WINDOW,
        f"{STUDIO}/{WINDOW}/score/window_seat.py#L70-L86",
        "rhythm(bar).plucks",
        label,
        "Compare with the original answer on eighths 1, 4 and 7 at bar 9.",
        f"Window Seat · glass over {chord}. Keep the guitar rhythm.",
        bar,
        slots,
        pitches[: len(slots)],
        "MIT",
        neighbors,
    )


def examples():
    """Only these reviewed excerpts enter a fresh rehearsal."""
    cues = plan()
    return (
        *(_window(bar, label) for bar, label in LABELS.items()),
        Phrase(
            "ending",
            COLLECTION,
            f"{ROOT}/{COLLECTION}/audible-patterns/ending.py#L5-L20",
            "cut(hop)",
            "Ordered ending across two bars.",
            "GBED shares four letters with GBDE. The last two notes trade places.",
            "Picked quarters · Em9, Cmaj9 and G6. Keep the tape in order.",
            1,
            tuple(range(0, 24, 2)),
            (67, 71, 76, 74, 71, 69, 67, 71, 74, 76, 67, 69),
            "Apache-2.0",
        ),
        Phrase(
            "one-note-early",
            HANDOFF,
            f"{ROOT}/{HANDOFF}/audible-patterns/lesson.py#L30-L34",
            "remove(theme) · take.pop()",
            "A seven-note repeat starts one eighth early.",
            "Rebinding the list keeps the eighth pitch in the original.",
            "Lead pickup over F♯maj9 into D♯m9. Keep the drums in 4/4.",
            10,
            tuple(range(-1, 6)),
            tuple(cue.pitch for cue in cues[71:78]),
            "Apache-2.0",
            tuple((cue.step - 72, cue.pitch) for cue in (*cues[64:71], *cues[78:88])),
        ),
    )


def _decode(row):
    digest, payload = row
    data = json.loads(payload)
    data["slots"] = tuple(data["slots"])
    data["notes"] = tuple(data["notes"])
    data["neighbors"] = tuple(map(tuple, data["neighbors"]))
    phrase = Phrase(**data)
    if phrase.digest != digest:
        raise ValueError("Rebuild the library from the reviewed scores.")
    return phrase


class Library:
    """A trusted local publisher supplies the entire authorized collection."""

    def __init__(self, path=":memory:"):
        self._db = sqlite3.connect(path)
        try:
            self._db.executescript("""
                CREATE TABLE IF NOT EXISTS phrases (
                    id TEXT PRIMARY KEY, audience TEXT, digest TEXT, payload TEXT
                );
                CREATE TABLE IF NOT EXISTS revoked (
                    project TEXT, id TEXT, PRIMARY KEY(project, id)
                );
                CREATE TABLE IF NOT EXISTS edition (
                    version INTEGER, format TEXT
                );
            """)
            if self._db.execute(
                "SELECT 1 FROM edition WHERE format != ?", (FORMAT,)
            ).fetchone():
                raise ValueError("Prepare a fresh library with this index format.")
        except BaseException:
            self._db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._db.close()

    @property
    def version(self):
        return self._db.execute("SELECT coalesce(max(version), 0) FROM edition").fetchone()[
            0
        ]

    def _advance(self):
        version = self.version + 1
        self._db.execute("DELETE FROM edition")
        self._db.execute("INSERT INTO edition VALUES (?, ?)", (version, FORMAT))

    def rebuild(self, sources):
        """SQLite holds the replacement privately until the verified commit."""
        with self._db:
            self._db.execute("DELETE FROM phrases")
            for i, phrase in enumerate(sources):
                if i >= MAX_PHRASES or type(phrase) is not Phrase:
                    raise ValueError(f"Supply up to {MAX_PHRASES} reviewed phrases.")
                self._db.execute(
                    "INSERT INTO phrases VALUES (?, ?, ?, ?)",
                    (phrase.id, phrase.audience, phrase.digest, phrase.payload),
                )
                row = self._db.execute(
                    "SELECT digest, payload FROM phrases WHERE id = ?", (phrase.id,)
                ).fetchone()
                if _decode(row) != phrase:
                    raise ValueError("Check the saved timing and rebuild the library.")
            self._advance()

    def revoke(self, project, id):
        with self._db:
            self._db.execute(
                "INSERT OR IGNORE INTO revoked VALUES (?, ?)", (_slug(project), _slug(id))
            )
            self._advance()

    def _permitted(self, project, id=None):
        return self._db.execute(
            """
            SELECT digest, payload FROM phrases AS p
            WHERE audience IN ('*', :project) AND (:id IS NULL OR p.id = :id)
            AND NOT EXISTS (
                SELECT 1 FROM revoked WHERE project = :project AND id = p.id
            ) ORDER BY p.id
        """,
            {"project": _slug(project), "id": id},
        )

    def eligible(self, project):
        return tuple(map(_decode, self._permitted(project)))

    def read(self, project, id, digest):
        row = self._permitted(project, _slug(id)).fetchone()
        return _decode(row) if row and row[0] == digest else None


def audition(phrase, start=0, stop=None):
    """Return the excerpt's source eighth and a solo line with quieter neighbors."""
    import numpy as np

    from .reference.lesson import RATE, STEP_SAMPLES
    from .reference.music import tone

    stop = len(phrase.notes) if stop is None else stop
    if not 0 <= start < stop <= len(phrase.notes):
        raise ValueError("Choose an ordered note span within the source.")
    selected = set(phrase.slots[start:stop])
    attacks = sorted((*zip(phrase.slots, phrase.notes), *phrase.neighbors))
    origin = min(0, attacks[0][0])
    release = 0.62
    length = (attacks[-1][0] - origin) * STEP_SAMPLES + round(release * RATE)
    audio = np.zeros((length, 2))
    for slot, note in attacks:
        offset = (slot - origin) * STEP_SAMPLES
        wave = tone(note, release, 0.004, 7, 0.56)
        gain = 0.24 if slot in selected else 0.055
        audio[offset : offset + len(wave)] += wave[:, None] * gain
    return (phrase.bar - 1) * STEPS_PER_BAR + origin, audio
