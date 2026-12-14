"""Build a studio to open locally or serve as static files with optional Node hosting."""

import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .compact import compact
from .home import ROOMS
from .identity import install_identity, public_origin
from .reading import approved, guides

LIMIT = 100_000_000
ENTRY_BUDGET = 100_000
ROOT = Path(__file__).resolve().parents[1]


def build(site: Path, origin=None, *, hosted=False):
    """Rebuild from the written scores in isolation. Admit only runtime files."""
    with TemporaryDirectory() as work:
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "score.home",
                *(["--cloudflare"] if hosted else []),
            ],
            cwd=work,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            stdout=subprocess.DEVNULL,
            check=True,
        )
        source = Path(work) / "rehearsals"
        site.mkdir()
        for room in (*ROOMS, "tour", "index"):
            shutil.copyfile(source / f"{room}.html", site / f"{room}.html")
        for asset in ("patchbay-cloud.js", "freeplay-bank.js"):
            shutil.copyfile(source / asset, site / asset)
        shutil.copytree(source / "home-audio", site / "home-audio")
    if hosted:
        shutil.copyfile(ROOT / "cloudflare/headers.txt", site / "_headers")
    home = site / "index.html"
    install_identity(site, origin)
    compact(site)
    guides(site)
    entry = len(gzip.compress(home.read_bytes(), mtime=0))
    if entry > ENTRY_BUDGET:
        raise ValueError("Check the opening page for embedded sound or unnecessary data.")
    print(f"Home page gzip: {entry:,} bytes")


def review_revision() -> str:
    """Identify an unmodified checkout before stamping a release."""

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Build a release from a clean checkout of the reviewed commit.")
    return git("rev-parse", "--verify", "HEAD")


def archive(site, output, node):
    """Publish only generated site files and the named Node entry points."""
    inventory = {}

    def write(name, data):
        # The host may run the server under a different account after extraction.
        entry = ZipInfo(name)
        entry.external_attr = 0o100644 << 16
        bundle.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=6)

    with ZipFile(output, "x") as bundle:
        for item in sorted(site.rglob("*")):
            if item.is_file():
                relative = item.relative_to(site).as_posix()
                data = item.read_bytes()
                write(("site/" if node else "") + relative, data)
                if node:
                    inventory[relative] = hashlib.sha256(data).hexdigest()
        if node:
            write("inventory.json", json.dumps(inventory))
            for name in (
                "index.js",
                "package.json",
                "package-lock.json",
                ".airo/config.json",
            ):
                write(name, approved("hosting/" + name))
    size = output.stat().st_size
    if size >= LIMIT:
        raise ValueError(f"{output.name} reaches the {LIMIT:,} byte upload limit.")
    print(f"{output.name}: {size:,} bytes")
    with output.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("rehearsals/delivery"))
    parser.add_argument("--static-only", action="store_true", help="Build site/ only.")
    parser.add_argument(
        "--origin", type=public_origin, help="HTTPS site root for public link previews."
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="Identify the clean Git checkout in release.json.",
    )
    parser.add_argument(
        "--cloudflare", action="store_true", help="Build the Workers AI site."
    )
    args = parser.parse_args()
    if args.cloudflare:
        args.static_only = True
    revision = review_revision() if args.release else None
    args.output.mkdir(parents=True, exist_ok=True)
    # A previous export can contain a musician's own recordings. Keep it intact.
    if any(args.output.iterdir()):
        parser.error("Choose a fresh folder with --output to keep the earlier files.")
    target = args.output / "site"
    with TemporaryDirectory(dir=args.output) as tmp:
        stage = Path(tmp)
        site = stage / "site"
        if args.cloudflare:
            from .cloud_music import write_catalog

            write_catalog()
        build(site, args.origin, hosted=args.cloudflare)
        (site / "release.json").write_text(
            json.dumps({"revision": revision}) + "\n", encoding="utf8"
        )
        if not args.static_only:
            sums = []
            for kind in ("offline", "node"):
                target_zip = stage / f"studio-{kind}.zip"
                digest = archive(site, target_zip, kind == "node")
                sums.append(f"{digest}  {target_zip.name}\n")
            (stage / "SHA256SUMS").write_text("".join(sums), encoding="ascii")
        if revision and review_revision() != revision:
            raise ValueError(
                "The checkout moved during the build. Rebuild the requested commit."
            )
        for item in stage.iterdir():
            item.rename(args.output / item.name)
    print((target / "index.html").resolve().as_uri())


if __name__ == "__main__":
    main()
