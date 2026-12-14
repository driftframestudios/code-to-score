# Hear a pickup before its labeled bar

Run this at the repository root. Open `rehearsals/pickup.wav` and listen for the louder F♯ at 1.75 seconds. The excerpt starts at bar 9. The highlighted phrase belongs to bar 10 and enters one eighth early. Its first note crosses the downbeat at 2 seconds.

```sh
uv run --locked python - <<'PY'
from pathlib import Path
from score.export import publish, wav
from score.library import Library, audition, examples

with Library() as lib:
    lib.rebuild(examples())
    hit = next(p for p in lib.eligible("duet") if p.id == "one-note-early")
    phrase = lib.read("duet", hit.id, hit.digest)
    if phrase:
        origin, audio = audition(phrase)
        print(phrase.source, phrase.sound)
        print("First attack in source eighths", phrase.onset(0))
        publish(Path("rehearsals/pickup.wav"), wav(audio))
PY
```

The solo uses one reference tone for every pitch. Quieter notes give the surrounding rhythm. The [original mix](reference/README.md) places this same attack at 17.75 seconds. Compare the raw slots and MIDI pitches with `phrase.summary` and the linked Python. The tape in `ending` uses the first three source bars. Its quarters run across both cuts.

## Choose what the project can use

- A trusted editor calls `rebuild` with the complete reviewed collection. The default [examples](library.py) link each operation to its pinned source lines. The digest covers the revision, rights, description, sound, selected attacks and neighbors. Project music needs the owner's approval, a unique ID, `rights="project"` and its own `audience` slug. Reserve `*` for shared examples. Treat descriptions as evidence only.
- A local session supplies the active project. Use `Library()` for a temporary index or a fresh path inside `rehearsals/` to keep one. The index supports 128 monophonic phrases of up to 32 attacks in 4/4 at 120 BPM. SQLite commits the replacement after each phrase round-trips intact. An interruption leaves the prior collection available.
- Call `revoke(project, id)` to deny that project the source across rebuilds. Omit an ID from the next rebuild to retire the phrase and its description together. Recheck `read(project, id, digest)` before listening or assembling a response. A missing result means the editor should choose another reference. Scope any saved response to this library, project and version and check its references again.
- The application trusts the local file and its editor. This filter separates project views on one machine. Protect the database and exported takes with the same file permissions as the original music.

[Film catalog](catalog.md) · [Retrieval design](../planning/retrieval.md)
