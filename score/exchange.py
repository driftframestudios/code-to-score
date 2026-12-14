"""Read the pitched lanes of a Pattern studio loop in a musician's Python session."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256
from itertools import islice
from pathlib import Path

from .note import LIMIT

FORMAT = "pattern-pitches/1"
MAX_BYTES = 2048
STEPS = 16


@dataclass(frozen=True, slots=True)
class Note:
    step: int
    voice: str
    base: int
    pitch: int


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: int
    digest: str
    guitar: tuple[Note, ...]
    answer: tuple[Note, ...]

    @property
    def pitches(self) -> tuple[int, ...]:
        return tuple(note.pitch for note in self.answer)

    def propose(self, pitches: Iterable[int]) -> str:
        """Return one pitch per existing answer note. Keep steps and voices fixed.

        >>> reply = (Note(9, "glass", 73, 73), Note(12, "glass", 78, 78),
        ...          Note(15, "glass", 70, 70))
        >>> take = Snapshot(2, "a" * 64, (), reply)
        >>> result = take.propose(reversed(take.pitches))
        >>> list(zip((n.step for n in take.answer), json.loads(result)[-1]))
        [(9, 70), (12, 78), (15, 73)]
        >>> take.pitches
        (73, 78, 70)
        """
        size = len(self.answer)
        # Read one extra value to reject both a trailing note and an endless stream.
        offered = tuple(islice(pitches, size + 1))
        if len(offered) != size:
            raise ValueError(f"Supply exactly {size} answer pitches.")
        for note, pitch in zip(self.answer, offered, strict=True):
            if not _allowed(note.base, pitch):
                raise ValueError(
                    f"Step {note.step} needs a MIDI integer within {LIMIT} "
                    f"semitones of {note.base}."
                )
        return json.dumps(
            [FORMAT, self.revision, self.digest, offered], separators=(",", ":")
        )


def _allowed(base, pitch):
    return type(pitch) is int and 0 <= pitch <= 127 and abs(pitch - base) <= LIMIT


def _lane(rows):
    if type(rows) is not list or len(rows) > STEPS:
        raise ValueError("Use one pitched line from Pattern studio.")
    result = []
    previous = -1
    for row in rows:
        if type(row) is not list or len(row) != 4:
            raise ValueError("Check the exported note.")
        step, voice, base, pitch = row
        if (
            type(step) is not int
            or not previous < step < STEPS
            or voice not in ("guitar", "keys", "glass")
            or type(base) is not int
            or not 0 <= base <= 127
            or not _allowed(base, pitch)
        ):
            raise ValueError("Check the step, instrument and pitches.")
        result.append(Note(step, voice, base, pitch))
        previous = step
    return tuple(result)


def load(path: str | Path) -> Snapshot:
    """Read an exported copy of the two pitched lines as data."""
    path = Path(path).expanduser()
    if not path.is_file():
        raise ValueError("Choose the downloaded JSON file.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Choose a two-bar snapshot up to 2 KiB.")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise ValueError("Choose a JSON snapshot from Pattern studio.") from error
    if type(data) is not list or len(data) != 5:
        raise ValueError("Use the Pattern studio snapshot format.")
    schema, revision, session, call, answer = data
    if (
        schema != FORMAT
        or type(revision) is not int
        or not 0 <= revision < 2**53
        or type(session) is not str
        or not 1 <= len(session) <= 48
        or not answer
    ):
        raise ValueError("Export a revision with a pitched answer.")
    return Snapshot(revision, sha256(raw).hexdigest(), _lane(call), _lane(answer))
