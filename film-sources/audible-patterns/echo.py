"""One opening, two endings. Listen for the cost of an incomplete cache key."""

from dataclasses import dataclass

Opening = tuple[str, str]
Notes = tuple[str, str, str]
Key = Opening | tuple[Opening, str]
CALL = ("Bb", "Ab")


def echo(cache, key, call, home):
    if key in cache:
        return cache[key]
    cache[key] = call + (home,)
    return cache[key]


@dataclass(frozen=True)
class Exchange:
    scene: str
    home: str
    key: Key
    before: tuple[tuple[Key, Notes], ...]
    after: tuple[tuple[Key, Notes], ...]
    notes: Notes
    hit: bool

    def events(self):
        """Eighth-note offsets from the start of the question."""
        return tuple(zip((0, 2, 8, 10, 12), CALL + self.notes, strict=True))


def plan():
    """Replay the same request with each dictionary design.

    >>> takes = {t.scene: t for t in plan()}
    >>> takes["old"].hit, takes["old"].notes
    (True, ('Bb', 'Ab', 'Gb'))
    >>> takes["new"].hit, takes["new"].notes
    (False, ('Bb', 'Ab', 'Db'))
    """
    cache = {}
    takes = []

    def ask(scene, home, key):
        before = tuple(cache.items())
        hit = key in cache
        notes = echo(cache, key, CALL, home)
        takes.append(
            Exchange(scene, home, key, before, tuple(cache.items()), notes, hit)
        )

    ask("opening", "Gb", CALL)
    ask("lookup", "Gb", CALL)
    ask("reuse", "Gb", CALL)
    ask("old", "Db", CALL)
    ask("inspect", "Db", CALL)

    cache = {}
    ask("pair", "Gb", (CALL, "Gb"))
    ask("repeat", "Gb", (CALL, "Gb"))
    ask("new", "Db", (CALL, "Db"))
    ask("store", "Db", (CALL, "Db"))
    ask("first", "Gb", (CALL, "Gb"))
    ask("second", "Db", (CALL, "Db"))
    cache.pop((CALL, "Gb"))
    ask("remove", "Db", (CALL, "Db"))
    ask("rebuild", "Gb", (CALL, "Gb"))
    ask("return", "Gb", (CALL, "Gb"))
    ask("away", "Db", (CALL, "Db"))
    ask("home", "Gb", (CALL, "Gb"))
    return tuple(takes)
