"""Build the offline comparison deck and optionally render the pinned film references."""

import argparse
from pathlib import Path

import numpy as np

from .afterglow_voices import voice as afterglow
from .catalog import TAPES, describe
from .export import encode, page, pcm, publish
from .soundscapes import studio, voice
from .tape_parts import studies
from .tape_references import cuts, originals


def stretch(times, source, target):
    """Keep each note's position in the phrase when the backing meter changes.

    >>> stretch(iter((460, 600)), 2000, 1500)
    (345, 450)
    >>> stretch((460, 600), 2000, 2000)
    (460, 600)
    """
    times = tuple(times)
    if source <= 0 or target <= 0 or any(t < 0 or t >= source for t in times):
        raise ValueError("Choose attacks inside a positive phrase.")
    return tuple(min(target - 1, round(time * target / source)) for time in times)


def arrangement(cut):
    part = studies(cut.flags)[cut.key]
    meter = TAPES[cut.key].clock
    if cut.key == "order":
        meter = (
            "6/8 · three bars" if "velvet" in cut.flags else "4/4 · two bars"
        ) + " · 250 ms eighth"
    pulse = {
        "chords": 500,
        "changes": 500,
        "drift": 625,
        "delays": 625,
        "chorus": 1250 / 3,
        "verses": 468.75,
        "pairing": 1000,
        "revisions": 750,
    }.get(cut.key, 750 if "velvet" in cut.flags else 500)
    if len(part["choices"]) != len(cut.starts):
        raise ValueError(f"Line up the comparisons with the film cues for {cut.key}.")
    return dict(
        **part,
        pulse=pulse,
        title=cut.title,
        flags=cut.flags,
        name=cut.name,
        revision=cut.revision,
        starts=cut.starts,
        frames=cut.frames,
        meter=meter,
    )


def add_sample(bank, name, note):
    sample = f"{name}-{note}"
    if sample not in bank:
        wave = afterglow("pluck", note) if name == "reel" else voice(name, note)
        bank[sample] = encode(pcm(wave / np.max(np.abs(wave))))


def player(with_originals):
    book = studio()
    lengths = {bar["edges"][-1] for song in book["tapes"] for bar in song["bars"][:-1]}
    for song in book["tapes"]:
        song["bars"].pop()  # The repeat follows the last measure, before the optional coda.
    bank = book["bank"]
    for song in book["tapes"]:
        for bar in song["bars"]:
            # Anchor the new lane to pitches actually in this bar, including the
            # written reply. Keep percussion separate from the pitch map.
            names = bar["plucks"] or list(bar["sounds"]) + [hit[1] for hit in bar["bed"]]
            pitches = {int(name.split("-")[1]) for name in names if "-" in name}
            bar["scale"] = sorted(n for n in pitches if n >= 48)
            if not bar["scale"]:
                raise ValueError("A lifted part needs a pitched destination.")
            for note in bar["scale"]:
                for name in ("plain", "finger", "reel"):
                    add_sample(bank, name, note)
    films = {}
    for key in TAPES:
        mixes = []
        for cut in cuts(key):
            mix = arrangement(cut)
            source = round(mix["span"] * book["rate"] / 1000)
            for choice in mix["choices"]:
                times = [note[0] for note in choice["notes"]]
                choice["positions"] = {
                    n: stretch(times, mix["span"], n) for n in lengths | {source}
                }
            for notes in (mix["backing"], *(option["notes"] for option in mix["choices"])):
                for _, note, *_ in notes:
                    if not note:
                        continue
                    for name in ("plain", "finger", "reel"):
                        add_sample(bank, name, note)
            mixes.append(mix)
        films[key] = {**describe(key), "mixes": mixes}
    return {**book, "films": films, "masters": with_originals}


def have_originals(folder):
    """Preserve the reference player when rebuilding the whole studio."""
    for key in TAPES:
        for cut in cuts(key):
            if not (folder / f"{cut.name}.wav").is_file():
                return False
            for frame in cut.frames:
                for layout in ("wide", "portrait"):
                    if not (folder / f"{cut.name}-{layout}-{frame}.webp").is_file():
                        return False
    return (folder / "LICENSE").is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--originals",
        type=Path,
        nargs="?",
        const=True,
        metavar="REPO",
        help="Use bundled film sources or supply a trusted upstream checkout.",
    )
    args = parser.parse_args()
    target = Path("rehearsals/tapes.html")
    if args.originals:
        originals(
            None if args.originals is True else args.originals, target.parent / "originals"
        )
    publish(target, page("tapes", player(have_originals(target.parent / "originals"))))
    print(target.resolve().as_uri())
