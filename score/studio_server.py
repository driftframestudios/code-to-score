"""Share the loopback boundary between a single player and the full studio."""

from enum import IntEnum
from math import ceil

from aiohttp import web

from .inference.models import Presets, load
from .inference.protocol import ReplyError
from .inference.session import Studio, TurnRunner
from .local_ollama import ManagedLane, Problem, Unavailable
from .operator_log import LOG

HOST = "127.0.0.1"
PORT = 8765
ADDRESS = f"{HOST}:{PORT}"
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": (
        "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' data:; "
        "frame-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
    ),
}


class RequestProblem(IntEnum):
    INPUT = 400
    ACCESS = 403
    SIZE = 413
    INTERNAL = 500


def failure(problem: RequestProblem | Problem, wait_ms: int = 0):
    """Share stable codes and the remaining pause. Keep provider text on the runner."""
    status = int(problem) if isinstance(problem, RequestProblem) else 503
    headers = HEADERS.copy()
    if wait_ms:
        headers["Retry-After"] = str(ceil(wait_ms / 1000))
    return web.json_response(
        {"code": problem.name.lower(), "retry_after_ms": wait_ms},
        status=status,
        headers=headers,
    )


def check_host(request):
    if request.headers.getall("Host", []) != [ADDRESS]:
        raise web.HTTPForbidden()


def routes(lane, proposals, studio=None):
    """Dispatch to a fixed set of local arrangers on the same inference lane."""

    async def diagnostics(request):
        check_host(request)
        return web.json_response((studio.lane if studio else lane).stats(), headers=HEADERS)

    async def arrange(runner, path, raw):
        turn = TurnRunner(runner, comparison=path == "/compare")
        return await proposals[path](turn, raw)

    async def write(request):
        def refuse(problem, wait_ms=0):
            route = "models" if request.path == "/models" else "arrangement"
            LOG.info(
                "request route=%s outcome=%s retry_after_ms=%d",
                route,
                problem.name.lower(),
                wait_ms,
            )
            return failure(problem, wait_ms)

        try:
            check_host(request)
            if (
                request.headers.getall("Origin", []) != [f"http://{ADDRESS}"]
                or request.content_type != "application/json"
            ):
                return refuse(RequestProblem.ACCESS)
            raw = await request.read()
            if studio is None:
                plan = await arrange(lane, request.path, raw)
            elif request.path == "/models":
                plan = await studio.command(raw)
            else:
                with studio.turn(request.headers.get("X-Score-Session")) as runner:
                    plan = await arrange(runner, request.path, raw)
            return web.json_response(plan, headers=HEADERS)
        except web.HTTPForbidden:
            return refuse(RequestProblem.ACCESS)
        except web.HTTPRequestEntityTooLarge:
            return refuse(RequestProblem.SIZE)
        except ReplyError as error:
            return refuse(error.problem)
        except (ValueError, RecursionError):
            return refuse(RequestProblem.INPUT)
        except TimeoutError:
            return refuse(Problem.DEADLINE)
        except Unavailable as error:
            current = studio.lane if studio else lane
            wait = (
                current.stats()["retry_after_ms"]
                if isinstance(current, ManagedLane) and error.problem != Problem.CLEANUP
                else 0
            )
            return refuse(error.problem, wait)
        except Exception:  # noqa: BLE001 — keep unexpected provider data out of HTTP logs
            return refuse(RequestProblem.INTERNAL)

    app = web.Application(client_max_size=2048)
    app.router.add_get("/diagnostics", diagnostics)
    if studio:
        app.router.add_post("/models", write)
    for endpoint in proposals:
        app.router.add_post(endpoint, write)
    return app


def application(lane, desk, propose, endpoint, studio=None):
    html = desk(local=True)

    async def index(request):
        check_host(request)
        return web.Response(
            body=html, content_type="text/html", charset="utf-8", headers=HEADERS
        )

    app = routes(lane, {endpoint: propose}, studio)
    app.router.add_get("/", index)
    return app


def run(app, *, browser=False, first_action=""):
    def ready(_):
        address = f"http://{ADDRESS}/"
        LOG.info("startup stage=listen outcome=ready")
        print(f"Open {address} in your browser.")
        if first_action:
            print(first_action)
        print("Press Ctrl+C to stop.", flush=True)
        if browser:
            from threading import Thread

            from .launcher import open_studio

            Thread(target=open_studio, args=(address,), daemon=True).start()

    web.run_app(
        app,
        host=HOST,
        port=PORT,
        handler_cancellation=True,
        access_log=None,
        print=ready,
    )


def serve(desk, propose, endpoint):
    studio = start()
    run(application(studio.lane, desk, propose, endpoint, studio))


def start(*, isolated_model=False):
    if isolated_model:
        return Studio(Presets(), isolated_model=True)
    try:
        return Studio(load())
    except (OSError, ValueError):
        raise SystemExit(
            "Check ~/.code-to-score/models.json or move it aside and restart."
        ) from None
