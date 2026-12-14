"""Play seven eighths in groups of three, two and two."""

from dataclasses import asdict
from pathlib import Path

from .arrangement import render, samples
from .band import instruments
from .clock import eighth_edges
from .export import encode, page, publish, wav
from .window_seat import Rhythm

TEMPO = 113
METER = (7, 8)
ORIGINAL = Rhythm((0, 3, 5), (2, 4, 6))
EARLIER = Rhythm(ORIGINAL.guitar, (2, 4, 5))


def loop():
    """Borrow the first two chords and their voices. Write a new rhythmic bed."""
    song, waves = instruments()
    bars = []
    keys = {"kick", "rim", "brush"}
    for chord, edges in zip(song["bars"][:2], eighth_edges(2, METER, TEMPO), strict=True):
        bass = chord["bed"][0]
        drums = [(edges[0], "kick", 0.34, 0.34)]
        drums.extend((edges[i], "rim", 0.13, 0.12) for i in (3, 5))
        drums.extend((edge, "brush", 0.035, 0.05) for edge in edges[:-1])
        bars.append({**chord, "edges": edges, "bed": [bass], "drums": drums})
        keys.update((bass[1], *chord["guitar"], *chord["plucks"]))
    song.update(
        meter=METER,
        bpm=TEMPO,
        bars=bars,
        form=[(1, "Seven")],
        patterns=[asdict(ORIGINAL)],
        earlier=asdict(EARLIER),
    )
    del song["bar"]  # Each bar has its own length on this clock.
    return song, samples({key: waves[key] for key in sorted(keys)})


def main():
    song, bank = loop()
    reference = Path("rehearsals/seven.wav")
    player = reference.with_suffix(".html")
    try:
        publish(reference, wav(render(song, bank)))
        song["bank"] = {key: encode(raw) for key, raw in bank.items()}
        publish(player, page("seven", song))
    except OSError as exc:
        raise SystemExit(f"Check the rehearsal folder. {exc}") from exc
    print(player.resolve().as_uri())
    print(reference.resolve().as_uri())


if __name__ == "__main__":
    main()
