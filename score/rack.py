"""Loop two bars from Window Seat and shape the glass reply."""

from pathlib import Path

from .arrangement import samples
from .band import event, instruments
from .export import encode, page, publish
from .reference.lesson import RATE

TAPES = ((9, "Glass reply"), (49, "Two-step"), (89, "Rim echo"))
STEP_MS = 5
MAX_MS = 500


def repeats(delay_ms: int):
    """Send two quieter repeats across the stereo field. Zero keeps the dry attack.

    >>> [frames for frames, *_ in repeats(125)]
    [0, 6000, 12000]
    >>> [frames for frames, *_ in repeats(0)]
    [0]
    """
    if type(delay_ms) is not int or delay_ms not in range(0, MAX_MS + 1, STEP_MS):
        raise ValueError(f"Choose 0–{MAX_MS} ms in steps of {STEP_MS}.")
    yield event(0, "", 0.17, 0.27)
    if delay_ms:
        for multiple, level, pan in ((1, 0.1, -0.65), (2, 0.054, 0.65)):
            frames = multiple * delay_ms * RATE // 1000
            yield (frames, *event(0, "", level, pan)[1:])


def rack():
    song, waves = instruments()
    bars = [song["bars"][bar] for start, _ in TAPES for bar in (start - 1, start)]
    keys = {key for bar in bars for key in (*bar["guitar"], *bar["plucks"])}
    keys.update(hit[1] for bar in bars for hit in (*bar["bed"], *bar["drums"]))
    song.update(
        form=TAPES,
        bars=bars,
        patterns=[song["patterns"][start // 2] for start, _ in TAPES],
        step=STEP_MS,
        echoes=[list(repeats(ms)) for ms in range(0, MAX_MS + 1, STEP_MS)],
    )
    return song, samples({key: waves[key] for key in sorted(keys)})


def main():
    song, raw = rack()
    song["bank"] = {key: encode(value) for key, value in raw.items()}
    player = Path("rehearsals/rack.html")
    try:
        publish(player, page("rack", song))
    except OSError as exc:
        raise SystemExit(f"Check the rehearsal folder. {exc}") from exc
    print(player.resolve().as_uri())


if __name__ == "__main__":
    main()
