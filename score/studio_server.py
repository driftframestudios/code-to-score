"""Share the loopback boundary between a single player and the full studio."""

from enum import IntEnum
from math import ceil

from aiohttp import web

from .gateway import Model
from .local_ollama import ManagedLane, Problem, Unavailable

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


def routes(lane, proposals):
    """Dispatch to a fixed set of local arrangers on the same inference lane."""

    async def diagnostics(request):
        check_host(request)
        return web.json_response(lane.stats(), headers=HEADERS)

    async def write(request):
        try:
            check_host(request)
            if (
                request.headers.getall("Origin", []) != [f"http://{ADDRESS}"]
                or request.content_type != "application/json"
            ):
                return failure(RequestProblem.ACCESS)
            plan = await proposals[request.path](lane, await request.read())
            return web.json_response(plan, headers=HEADERS)
        except web.HTTPForbidden:
            return failure(RequestProblem.ACCESS)
        except web.HTTPRequestEntityTooLarge:
            return failure(RequestProblem.SIZE)
        except (ValueError, RecursionError):
            return failure(RequestProblem.INPUT)
        except TimeoutError:
            return failure(Problem.DEADLINE)
        except Unavailable as error:
            wait = lane.stats()["retry_after_ms"] if isinstance(lane, ManagedLane) else 0
            return failure(error.problem, wait)
        except Exception:  # noqa: BLE001 — keep unexpected provider data out of HTTP logs
            return failure(RequestProblem.INTERNAL)

    app = web.Application(client_max_size=2048)
    app.router.add_get("/diagnostics", diagnostics)
    for endpoint in proposals:
        app.router.add_post(endpoint, write)
    return app


def application(lane, desk, propose, endpoint):
    html = desk(local=True)

    async def index(request):
        check_host(request)
        return web.Response(
            body=html, content_type="text/html", charset="utf-8", headers=HEADERS
        )

    app = routes(lane, {endpoint: propose})
    app.router.add_get("/", index)
    return app


def run(app):
    web.run_app(
        app,
        host=HOST,
        port=PORT,
        handler_cancellation=True,
        access_log=None,
        print=lambda _: print(
            f"Open http://{ADDRESS}/ · Press Ctrl+C to stop.", flush=True
        ),
    )


def serve(desk, propose, endpoint):
    run(application(ManagedLane(Model()), desk, propose, endpoint))
