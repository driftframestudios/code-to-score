"""Build a studio to open locally or serve as static files with optional Node hosting."""

import argparse
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .compact import bundle, compact
from .freeplay import VOICE_FILES
from .home import HOME_AUDIO, ROOMS
from .identity import install_identity, portable_page, public_origin, public_preview
from .launcher import build_environment, child_environment, private_directory
from .reading import AGENT_INDEX, approved, guides
from .release_zip import write_member
from .routes import addresses, served_page
from .second_wind_score import TAPE_KEYS

LIMIT = 100_000_000
ENTRY_BUDGET = 100_000
ROOT = Path(__file__).resolve().parents[1]


def tools_ready() -> bool:
    """Catch a missing or stale install before rendering the scores."""
    tools = ROOT / "tools/compact"
    packages = json.loads((tools / "package-lock.json").read_bytes())["packages"]
    try:
        for name, package in packages.items():
            if not name:
                continue
            manifest = json.loads((tools / name / "package.json").read_bytes())
            if not isinstance(manifest, dict) or manifest.get("version") != package["version"]:
                return False
    except (OSError, ValueError):
        return False
    return shutil.which("node") is not None


def minify_files(*files: Path):
    """Compact generated code in private staging before assigning digests."""
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Install Node 22 for compact ZIPs or preview with --readable.")
    with private_directory("cts-pages-") as work:
        subprocess.run(
            [
                node,
                str(ROOT / "tools/compact/build.mjs"),
                *(str(file.resolve()) for file in files),
            ],
            cwd=work,
            env=child_environment(work),
            stdin=subprocess.DEVNULL,
            check=True,
            timeout=120,
        )


def build(site: Path, origin=None, *, hosted=False, minify=False):
    """Rebuild from the written scores in isolation. Admit only runtime files."""
    with private_directory("cts-delivery-") as work:
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "score.home",
                *(["--cloudflare"] if hosted else []),
            ],
            cwd=work,
            env=build_environment(work, ROOT),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        source = Path(work) / "rehearsals"
        site.mkdir()
        for room in (*ROOMS, "tour", "index"):
            shutil.copyfile(source / f"{room}.html", site / f"{room}.html")
        for asset in (
            "patchbay-cloud.js",
            "tapes-worker.js",
            *VOICE_FILES.values(),
            *(f"wind-{key}.js" for key in TAPE_KEYS),
        ):
            shutil.copyfile(source / asset, site / asset)
        (site / "home-audio").mkdir()
        for clip in HOME_AUDIO.values():
            shutil.copyfile(source / clip, site / clip)
    if hosted:
        shutil.copyfile(ROOT / "cloudflare/headers.txt", site / "_headers")
    home = site / "index.html"
    install_identity(site, origin, rooms=ROOMS)
    bank_digests = compact(site, prepare_worker=minify_files if minify else None)
    guides(site)
    if minify:
        minify_files(*sorted(site.rglob("*.html")))
    entry = len(gzip.compress(home.read_bytes(), mtime=0))
    if entry > ENTRY_BUDGET:
        raise ValueError("Check the opening page for embedded sound or unnecessary data.")
    print(f"Home page gzip: {entry:,} bytes")
    return bank_digests


def previous_players(site: Path):
    """Keep tabs from the single-bank release playable across the next upload."""
    from .freeplay import bank

    legacy = bundle((key, 1, raw) for key, raw in bank().items())
    (site / "freeplay-voices-v2.js").write_bytes(legacy)
    # Node serves these old names from its verified inventory without copies.
    for source in (site / "sounds").glob("*/*.js"):
        if source.name.startswith("wind-") or source.name == "patchbay-cloud.js":
            shutil.copyfile(source, site / source.name)


def review_revision() -> str:
    """Identify an unmodified checkout before stamping a release."""

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Build a release from a clean checkout of the reviewed commit.")
    return git("rev-parse", "--verify", "HEAD")


def archive(site, output, node, *, relay=None, origin=None):
    """Publish only generated site files and the named Node entry points."""
    inventory = {}
    paths = (
        addresses(p.relative_to(site).as_posix() for p in sorted(site.rglob("*.html")))
        if node
        else {}
    )

    with ZipFile(output, "x") as bundle:
        for item in sorted(site.rglob("*")):
            if item.is_file():
                relative = item.relative_to(site).as_posix()
                if relative == "_headers":
                    continue  # Only the static Worker reads this file.
                if not node and (relative in {"robots.txt", AGENT_INDEX} or public_preview(relative)):
                    continue
                data = item.read_bytes()
                if not node and item.suffix == ".html":
                    data = portable_page(data)
                if "/" + relative in paths:
                    data = served_page(data, relative, paths, origin)
                write_member(bundle, ("site/" if node else "") + relative, data)
                if node:
                    inventory[relative] = hashlib.sha256(data).hexdigest()
        if node:
            write_member(bundle, "inventory.json", json.dumps(inventory))
            write_member(bundle, "routes.json", json.dumps(paths))
            for name in (
                "index.js",
                "runtime.cjs",
                "package.json",
                "package-lock.json",
                ".airo/config.json",
            ):
                data = approved("hosting/" + name)
                if relay and name == "package.json":
                    package = json.loads(data)
                    package["studioRelay"] = relay
                    data = json.dumps(package, indent=2).encode()
                    write_member(bundle, "relay.js", approved("hosting/relay.js"))
                write_member(bundle, name, data)
    size = output.stat().st_size
    if size >= LIMIT:
        raise ValueError(f"{output.name} reaches the {LIMIT:,} byte upload limit.")
    with output.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("rehearsals/delivery"))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--static-only", action="store_true", help="Build site/ only.")
    parser.add_argument(
        "--origin", type=public_origin, help="HTTPS site root for public link previews."
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="Stamp a clean revision and verify audio and secrets before delivery.",
    )
    modes.add_argument(
        "--cloudflare", action="store_true", help="Build the Workers AI site."
    )
    modes.add_argument(
        "--node-with-cloudflare",
        action="store_true",
        help="Build a hosted Node ZIP for same-origin /api/* Worker routes.",
    )
    parser.add_argument(
        "--worker-origin",
        type=public_origin,
        help="Relay from Node to the studio’s api subdomain or a legacy workers.dev address.",
    )
    parser.add_argument(
        "--readable",
        action="store_true",
        help="Keep inline sources readable in local preview ZIPs. Requires only Python.",
    )
    args = parser.parse_args()
    static = args.static_only or args.cloudflare
    if args.readable and (args.release or static):
        parser.error("Use --readable with a local ZIP preview. Release ZIPs use compact pages.")
    minify = not (static or args.readable)
    hosted = args.cloudflare or args.node_with_cloudflare
    if args.node_with_cloudflare and not args.origin:
        parser.error("Give the HTTPS site root for the Worker route with --origin.")
    relay = None
    if args.worker_origin:
        if (
            not args.node_with_cloudflare
            or args.origin == args.worker_origin
            or not (
                args.worker_origin == args.origin.replace("https://", "https://api.", 1)
                or re.fullmatch(
                    r"https://[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev", args.worker_origin
                )
            )
        ):
            parser.error("Use a separate Worker address with --node-with-cloudflare.")
        relay = {"site": args.origin, "worker": args.worker_origin}
    if minify and not tools_ready():
        parser.error(
            "Select Node 22 and run npm ci --prefix tools/compact --ignore-scripts. "
            "For a Python-only ZIP preview, use --readable."
        )
    revision = review_revision() if args.release else None
    args.output.mkdir(parents=True, exist_ok=True)
    # A previous export can contain a musician's own recordings. Keep it intact.
    if any(args.output.iterdir()):
        parser.error("Choose a fresh folder with --output to keep the earlier files.")
    packages = ("node-ai",) if hosted else ("offline", "node")
    print("Building the Code to Score players and guides…", flush=True)
    target = args.output / "site"
    with TemporaryDirectory(dir=args.output) as tmp:
        stage = Path(tmp)
        site = stage / "site"
        if hosted:
            from .cloud_music import write_catalog

            write_catalog()
        banks = build(site, args.origin, hosted=hosted, minify=minify)
        if static:
            previous_players(site)
        (site / "release.json").write_text(
            json.dumps({"revision": revision}) + "\n", encoding="utf8"
        )
        if args.node_with_cloudflare:
            (stage / "worker-route.txt").write_text(
                args.origin + "/api/*\n", encoding="ascii"
            )
        if not (args.static_only or args.cloudflare):
            sums = []
            for kind in packages:
                target_zip = stage / f"studio-{kind}.zip"
                digest = archive(
                    site, target_zip, kind != "offline", relay=relay, origin=args.origin
                )
                sums.append(f"{digest}  {target_zip.name}\n")
            (stage / "SHA256SUMS").write_text("".join(sums), encoding="ascii")
        if revision:
            from .release_audit import audit_release

            print("Verifying audio and scanning the release with BetterLeaks…", flush=True)
            audit_release(stage, expected=banks)
        if revision and review_revision() != revision:
            raise ValueError(
                "The checkout moved during the build. Rebuild the requested commit."
            )
        for item in stage.iterdir():
            item.rename(args.output / item.name)
    if hosted:
        print("Studio files are ready in", target)
        if args.cloudflare:
            print("Follow docs/cloudflare.md for a Worker package dry run.")
    else:
        print("Open the local preview at", (target / "index.html").resolve().as_uri())
    if not static:
        uses = {
            "offline": "Share for offline playback",
            "node": "Use for Node hosting",
            "node-ai": "Use for Node hosting with Workers AI",
        }
        for kind in packages:
            package = args.output / f"studio-{kind}.zip"
            print(f"{uses[kind]} — {package} ({package.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
