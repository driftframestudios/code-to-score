"""Regenerate the original soundtracks and cue pictures from local, pinned sources."""

import io
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from .catalog import TAPES
from .film_sources import restore

# Seconds from the opening of each film. Each entry identifies a comparison
# take and a representative still measured from that take's own downbeat.
CUES = {
    "lesson": ((8, 16, 30), 1.75),
    "duet": ((24, 32), 0.75),
    "loops": ((0, 10, 18), 0.25),
    "answers": ((8, 16), 0.5),
    "space": ((12, 22, 32), 0.5),
    "hits": ((8, 24, 36), 1.5),
    "harmony": ((24, 32, 40), 0.25),
    "ending": ((14, 28, 44, 48), 1),
    "echo": ((12, 28), 3),
    "beat": ((12, 28, 52), 1.5),
    "circles": ((16, 36, 52), 0.25),
    "takes": ((32, 36, 44, 60), 1.25),
    "delays": ((5, 10, 30), 1.5),
    "order": ((12, 16, 44, 48), 0.65),
    "breakbeat": ((56, 60), 0.65),
    "chords": ((20, 45), 3),
    "changes": ((56, 63, 70), 2),
    "revisions": ((30, 54, 72), 1),
    "drift": ((40, 45, 50), 2.05),
    "ties": ((56, 60, 64), 1.1875),
    "chorus": ((25, 60), 0.625),
    "verses": ((0, 37.5, 67.5), 4),
    "pairing": ((65, 70, 75, 80), 4),
}
HISTORY = {
    "duet": ("bb2b3196b7d0974488ed9a960563769a6aa5d3f9", "Earlier guitar"),
    "verses": ("03d06e4ece6832bcb5a96c853522f3c5227ddcd4", "Sliding bass"),
}


@dataclass(frozen=True)
class Cut:
    key: str
    revision: str
    flags: str
    title: str

    @property
    def name(self):
        suffix = self.flags.replace("--mix ", "").replace("--", "").replace(" ", "-")
        return f"{self.key}-{self.revision[:10]}-{suffix or 'studio'}"

    @property
    def starts(self):
        values = CUES[self.key][0]
        if self.key == "order" and "velvet" in self.flags:
            return tuple(n * 9 / 8 for n in values)
        return values

    @property
    def frames(self):
        fps = 24 if self.key == "lesson" else 48
        return [round((s + CUES[self.key][1]) * fps) for s in self.starts]

    def available(self, folder):
        """Offer this soundtrack only with its credit and both views at every cue."""
        pictures = (
            folder / f"{self.name}-{layout}-{frame}.webp"
            for frame in self.frames
            for layout in ("wide", "portrait")
        )
        files = (folder / "LICENSE", folder / f"{self.name}.wav", *pictures)
        return all(path.is_file() and path.stat().st_size > 0 for path in files)


def cuts(key):
    tape = TAPES[key]
    for flags in tape.mixes:
        title = flags.replace("--mix ", "").replace("--", "").replace("-", " ").title()
        yield Cut(key, tape.revision, flags, title or "Studio")
    if key in HISTORY:
        revision, title = HISTORY[key]
        yield Cut(key, revision, "", title)


def extract(root, revision, dest):
    """Use only files from the named commit. Exclude working-tree changes and links."""
    command = [
        "git",
        "--no-replace-objects",
        "-C",
        str(root),
        "archive",
        revision,
        "LICENSE",
        "audible-patterns",
        "collaboration/impact-map-visual-variants/movie/movie_writer.py",
        "collaboration/impact-map-visual-variants/movie/movie_clock.py",
    ]
    stream = subprocess.run(command, stdout=subprocess.PIPE, check=True)
    with tarfile.open(fileobj=io.BytesIO(stream.stdout)) as archive:
        members = [
            m
            for m in archive
            if m.isfile() and (m.name.endswith(".py") or m.name == "LICENSE")
        ]
        archive.extractall(dest, members=members, filter="data")


def originals(root, output, *, film=None):
    """Render off the main process. Each cut owns its module paths and audio buffers."""
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        keys = (film,) if film else TAPES
        for key in keys:
            for cut in cuts(key):
                source = Path(work, cut.revision)
                if not source.exists():
                    if root is None:
                        restore(cut.revision, source)
                    else:
                        extract(root.resolve(), cut.revision, source)
                print(f"Rendering {TAPES[key].title} · {cut.title}", flush=True)
                with TemporaryDirectory(dir=output) as scratch:
                    staged = Path(scratch)
                    subprocess.run(
                        [
                            sys.executable,
                            "-I",
                            "-B",
                            str(Path(__file__).with_name("tape_capture.py")),
                            str(source / "audible-patterns"),
                            str(staged.resolve()),
                            key,
                            cut.name,
                            cut.flags,
                            *(str(n) for n in cut.frames),
                        ],
                        check=True,
                    )
                    for asset in staged.iterdir():
                        asset.replace(output / asset.name)
                (output / "LICENSE").write_bytes((source / "LICENSE").read_bytes())
