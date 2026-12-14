"""Build a studio to open locally or serve as static files with optional Node hosting."""

import argparse
import gzip
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from .compact import compact
from .home import ROOMS
from .identity import install_identity, public_origin
from .reading import guides

LIMIT = 100_000_000
ENTRY_BUDGET = 100_000
ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "hosting"


def build(site: Path, origin=None):
    """Rebuild from the written scores in isolation. Admit only runtime files."""
    with TemporaryDirectory() as work:
        subprocess.run(
            [sys.executable, "-B", "-m", "score.home"],
            cwd=work,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            stdout=subprocess.DEVNULL,
            check=True,
        )
        source = Path(work) / "rehearsals"
        site.mkdir()
        for room in (*ROOMS, "tour", "index"):
            shutil.copyfile(source / f"{room}.html", site / f"{room}.html")
        shutil.copyfile(source / "patchbay-cloud.js", site / "patchbay-cloud.js")
        shutil.copytree(source / "home-audio", site / "home-audio")
    home = site / "index.html"
    install_identity(site, origin)
    compact(site)
    guides(site)
    entry = len(gzip.compress(home.read_bytes(), mtime=0))
    if entry > ENTRY_BUDGET:
        raise ValueError("Check the opening page for embedded sound or unnecessary data.")
    print(f"Home page gzip: {entry:,} bytes")


def archive(site, output, node):
    """Keep the static tree separate from host scripts and build dependencies."""
    with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=6) as bundle:
        for item in sorted(site.rglob("*")):
            if item.is_file():
                relative = item.relative_to(site)
                bundle.write(item, Path("site") / relative if node else relative)
        if node:
            for name in ("index.js", "package.json"):
                bundle.write(HOST / name, name)
    size = output.stat().st_size
    if size >= LIMIT:
        raise ValueError(f"{output.name} reaches the {LIMIT:,} byte upload limit.")
    print(f"{output.name}: {size:,} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("rehearsals/delivery"))
    parser.add_argument("--static-only", action="store_true", help="Build site/ only.")
    parser.add_argument(
        "--origin", type=public_origin, help="HTTPS site root for public link previews."
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    # A previous export can contain a musician's own recordings. Keep it intact.
    if any(args.output.iterdir()):
        parser.error("Choose a fresh folder with --output to keep the earlier files.")
    target = args.output / "site"
    with TemporaryDirectory(dir=args.output) as tmp:
        stage = Path(tmp)
        site = stage / "site"
        build(site, args.origin)
        if not args.static_only:
            for kind in ("offline", "node"):
                archive(site, stage / f"studio-{kind}.zip", kind == "node")
        for item in stage.iterdir():
            item.rename(args.output / item.name)
    print((target / "index.html").resolve().as_uri())


if __name__ == "__main__":
    main()
