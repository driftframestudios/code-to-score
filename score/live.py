"""Open every instrument and the optional local arranger at one loopback address."""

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


def application(site, lane):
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
    )
    for path in files:
        app.router.add_get(path, read)
    return app


def main():
    try:
        from .gateway import Model
        from .local_ollama import ManagedLane
        from .studio_server import run
    except ModuleNotFoundError:
        sys.exit(
            "Use the local studio command in the README to include the optional tools."
        )

    print("Building the studio from the written scores…", flush=True)
    with TemporaryDirectory(prefix="code-to-score-") as work:
        subprocess.run(
            [sys.executable, "-B", "-c", "from score.home import build; build(local=True)"],
            cwd=work,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            stdout=subprocess.DEVNULL,
            check=True,
        )
        run(application(Path(work) / "rehearsals", ManagedLane(Model())))


if __name__ == "__main__":
    main()
