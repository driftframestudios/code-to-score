"""Open every instrument and the optional local arranger at one loopback address."""

import argparse
import errno
import subprocess
import sys
from contextlib import ExitStack, nullcontext
from pathlib import Path
from time import monotonic

SETUP = (
    "From the checkout folder, run this command to install the required Python packages and start the recorded studio.\n"
    "uv run --locked --extra local python -m score.live --no-browser --recorded-only"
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
from .launcher import build_environment, local_runner, private_directory
from .operator_log import LOG, add_diagnostic_option, diagnostic_logging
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


def build_site(work, *, recorded_only):
    """Build the players in private scratch. Nested room exports inherit this list."""
    env = build_environment(work, ROOT)
    action = "build()" if recorded_only else "build(local=True)"
    subprocess.run(
        [sys.executable, "-B", "-c", "from score.home import build; " + action],
        cwd=work,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        check=True,
    )
    site = Path(work) / "rehearsals"
    local_pages(site, addresses(EXPORTS))
    return site


def application(site, lane=None, studio=None):
    """With no model lane, serve only the same reviewed files and redirects."""
    from aiohttp import web

    from .studio_server import HEADERS, check_host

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

    if lane is None:
        app = web.Application(client_max_size=2048)
    else:
        from . import directions, duet, freeplay, listening, sketch, voicing
        from .studio_server import routes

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
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--no-runner",
        action="store_true",
        help="Use a runner you manage. Keep model discovery and requests available.",
    )
    modes.add_argument(
        "--recorded-only",
        action="store_true",
        help="Play recordings and use browser rules with model requests off.",
    )
    modes.add_argument(
        "--isolated-model",
        action="store_true",
        help="Use the prepared Ollama worker image. See runbooks/isolation.md.",
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="Open the printed address yourself"
    )
    add_diagnostic_option(parser)
    args = parser.parse_args()
    if args.port in RUNTIMES.values():
        parser.error("Choose a studio port separate from the model runner ports, such as 8766.")
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port between 1024 and 65535.")
    with diagnostic_logging(args.diagnostic_log):
        run_studio(args)


def run_studio(args: argparse.Namespace):
    try:
        from . import studio_server
        from .studio_server import run, start
    except ModuleNotFoundError as error:
        if error.name not in {"aiohttp", "httpx", "langchain_core", "langchain_ollama"}:
            raise
        LOG.info("startup stage=dependencies outcome=required_package_missing")
        sys.exit(SETUP)

    studio_server.PORT = args.port
    studio_server.ADDRESS = f"{studio_server.HOST}:{args.port}"
    if args.recorded_only:
        mode = "recorded"
        print("Recorded mode · Play recordings or use browser rules. Model requests are off.")
        studio = None
    elif args.isolated_model:
        mode = "isolated"
        print("Isolated Ollama · Verify the prepared worker with a new soundcheck in Free Play.")
        studio = start(isolated_model=True)
    else:
        mode = "operator_runner" if args.no_runner else "native"
        if args.no_runner:
            print("Your runner · Use Find models to see what the running service lists.")
        try:
            studio = start()
        except SystemExit:
            LOG.info("startup stage=preferences outcome=needs_attention")
            raise
    LOG.info("startup mode=%s", mode)
    with ExitStack() as stack:
        try:
            work = stack.enter_context(private_directory("code-to-score-"))
        except OSError:
            LOG.info("startup stage=scratch outcome=unavailable")
            sys.exit(
                "Check free space and write access for the temporary workspace, then restart."
            )
        print("Building players and sounds from the Python scores…", flush=True)
        started = monotonic()
        try:
            site = build_site(work, recorded_only=args.recorded_only)
        except subprocess.CalledProcessError:
            LOG.info("startup stage=build outcome=child_stopped")
            sys.exit(
                "The Python build stopped. Read its terminal error, then see docs/setup.md for recovery."
            )
        except (OSError, ValueError):
            LOG.info("startup stage=build outcome=workspace_unavailable")
            sys.exit(
                "Check the checkout and its temporary build folder, then restart. See docs/setup.md."
            )
        LOG.info(
            "startup stage=build outcome=ready elapsed_ms=%d", (monotonic() - started) * 1000
        )
        lane = studio.lane if studio is not None else None
        try:
            app = application(site, lane, studio)
        except (OSError, ValueError):
            LOG.info("startup stage=players outcome=incomplete")
            sys.exit("The build is missing a player or sound file. Restart from a complete checkout.")
        runner = nullcontext()
        if lane is not None and not (args.no_runner or args.isolated_model):
            runner = local_runner(lane.model.provider)
        with runner:
            try:
                run(
                    app,
                    browser=not args.no_browser,
                    first_action=(
                        "Open AI Lab for a recorded decision or Quick mix for browser rules."
                        if args.recorded_only
                        else "In Free Play, choose Find models to check the runner, or Quick mix to keep composing."
                    ) + "\nStartup help https://github.com/driftframestudios/code-to-score/blob/main/docs/setup.md#fix-local-startup",
                )
            except OSError as exc:
                if exc.errno == errno.EADDRINUSE:
                    LOG.info("startup stage=listen outcome=port_in_use")
                    alternate = 8767 if args.port == 8766 else 8766
                    sys.exit(
                        f"Port {args.port} is in use. Rerun this command with --port {alternate}."
                    )
                LOG.info("startup stage=listen outcome=unavailable")
                sys.exit(
                    "Choose a free loopback port with --port and restart. See docs/setup.md for recovery."
                )


if __name__ == "__main__":
    main()
