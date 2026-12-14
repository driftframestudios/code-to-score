"""Open every instrument and the optional local arranger at one loopback address."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .home import ROOMS
from .identity import ASSETS
from .reading import READINGS

ROOT = Path(__file__).resolve().parents[1]


EXPORTS = {
    "LICENSE",
    "score/reference/LICENSE",
    "patchbay-cloud.js",
    "freeplay-bank.js",
    "planning/ai-systems-service-blueprint.html",
    *(f"{room}.html" for room in (*ROOMS, "tour", "index", "developer")),
    *(f"identity/{name}" for name in ASSETS),
    *(f"{folder}/{name}.md.html" for folder in READINGS for name in READINGS[folder]),
    *(
        f"home-audio/{clip}.wav"
        for clip in ("49", "57", "89", "93", "original", "mirror", "held")
    ),
}


def assets(site):
    """Register exported players and their published resources. Keep the tree private."""
    site = site.resolve()
    files = {"/" + name: site / name for name in EXPORTS}
    if any(path.resolve() != path or not path.is_file() for path in files.values()):
        raise ValueError("Rebuild the complete studio before opening it.")
    files["/"] = files["/index.html"]
    return files


def application(site, lane, studio=None):
    from aiohttp import web

    from . import duet, freeplay, listening, sketch, voicing
    from .studio_server import HEADERS, check_host, routes

    files = assets(site)

    async def read(request):
        check_host(request)
        return web.FileResponse(files[request.path], headers=HEADERS)

    app = routes(
        lane,
        {
            "/duet": duet.reply,
            "/voicing": voicing.reply,
            "/arrange": sketch.arrange,
            "/compose": freeplay.propose,
            "/compare": listening.propose,
        },
        studio,
    )
    for path in files:
        app.router.add_get(path, read)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Studio loopback port")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535.")
    try:
        from . import studio_server
        from .studio_server import run, start
    except ModuleNotFoundError:
        sys.exit(
            "Use the local studio command in the README to include the optional tools."
        )

    studio_server.PORT = args.port
    studio_server.ADDRESS = f"{studio_server.HOST}:{args.port}"
    studio = start()
    print("Building the studio from the written scores…", flush=True)
    with TemporaryDirectory(prefix="code-to-score-") as work:
        subprocess.run(
            [sys.executable, "-B", "-c", "from score.home import build; build(local=True)"],
            cwd=work,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            stdout=subprocess.DEVNULL,
            check=True,
        )
        run(application(Path(work) / "rehearsals", studio.lane, studio))


if __name__ == "__main__":
    main()
