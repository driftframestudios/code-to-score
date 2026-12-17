"""Open every instrument and the optional local arranger at one loopback address."""

import argparse
import errno
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SETUP = (
    "Start from the repository root. This command installs the local Python packages and starts the local server.\n"
    "uv run --locked --extra local python -m score.live --no-browser --no-runner"
)
try:
    from .freeplay import VOICE_FILES
except ModuleNotFoundError as error:
    if __name__ == "__main__" and error.name == "numpy":
        sys.exit(SETUP)
    raise

from .home import ROOMS
from .identity import ASSETS
from .inference.models import RUNTIMES
from .launcher import local_runner
from .reading import AGENT_INDEX, READINGS, SONG_EXAMPLE, SONG_GUIDE, SONG_SCHEMA
from .routes import addresses, local_pages
from .second_wind_score import TAPE_KEYS

ROOT = Path(__file__).resolve().parents[1]


EXPORTS = {
    AGENT_INDEX,
    "LICENSE",
    "robots.txt",
    "score/reference/LICENSE",
    "patchbay-cloud.js",
    *VOICE_FILES.values(),
    "tapes-worker.js",
    *(f"wind-{key}.js" for key in TAPE_KEYS),
    "planning/ai-systems-service-blueprint.html",
    SONG_GUIDE,
    SONG_EXAMPLE,
    SONG_SCHEMA,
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
    return files


def application(site, lane, studio=None):
    from aiohttp import web

    from . import directions, duet, freeplay, listening, sketch, voicing
    from .studio_server import HEADERS, check_host, routes

    files = assets(site)
    aliases = {}
    for source, address in addresses(EXPORTS).items():
        files[address] = files.pop(source)
        aliases[source] = address
        if address != "/":
            aliases[address + "/"] = address

    async def redirect(request):
        check_host(request)
        suffix = request.rel_url.raw_query_string
        destination = aliases[request.path] + ("?" + suffix if suffix else "")
        return web.Response(status=308, headers={**HEADERS, "Location": destination})

    async def read(request):
        check_host(request)
        return web.FileResponse(files[request.path], headers=HEADERS)

    app = routes(
        lane,
        {
            "/duet": duet.reply,
            "/voicing": voicing.reply,
            "/arrange": sketch.arrange,
            "/compose": directions.composer(freeplay.propose),
            "/compare": listening.propose,
        },
        studio,
    )
    for path in files:
        app.router.add_get(path, read)
    for path in aliases:
        app.router.add_get(path, redirect)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Studio loopback port")
    parser.add_argument(
        "--no-runner", action="store_true", help="Manage the model runner yourself"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="Open the printed address yourself"
    )
    args = parser.parse_args()
    if args.port in RUNTIMES.values():
        parser.error("Choose a studio port separate from the model runner ports, such as 8766.")
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535.")
    try:
        from . import studio_server
        from .studio_server import run, start
    except ModuleNotFoundError:
        sys.exit(SETUP)

    studio_server.PORT = args.port
    studio_server.ADDRESS = f"{studio_server.HOST}:{args.port}"
    studio = start()
    print("Building Code to Score from the Python scores…", flush=True)
    with TemporaryDirectory(prefix="code-to-score-") as work:
        try:
            subprocess.run(
                [sys.executable, "-B", "-c", "from score.home import build; build(local=True)"],
                cwd=work,
                env={**os.environ, "PYTHONPATH": str(ROOT)},
                stdout=subprocess.DEVNULL,
                check=True,
            )
        except subprocess.CalledProcessError:
            sys.exit(
                "The Python score build stopped. Review the error above, then rerun this command."
            )
        site = Path(work) / "rehearsals"
        local_pages(site, addresses(EXPORTS))
        app = application(site, studio.lane, studio)
        provider = None if args.no_runner else studio.lane.model.provider
        with local_runner(provider):
            try:
                run(
                    app,
                    browser=not args.no_browser,
                    first_action=(
                        "Startup help: https://github.com/driftframestudios/code-to-score/"
                        "blob/main/docs/setup.md#fix-local-startup"
                    ),
                )
            except OSError as exc:
                if exc.errno == errno.EADDRINUSE:
                    alternate = 8767 if args.port == 8766 else 8766
                    sys.exit(
                        f"Port {args.port} is in use. Rerun this command with --port {alternate}."
                    )
                sys.exit(f"Check the local server settings and rerun this command. {exc}")


if __name__ == "__main__":
    main()
