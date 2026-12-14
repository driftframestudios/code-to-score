"""Share the loopback boundary between a single player and the full studio."""

from math import ceil

from aiohttp import web

from .gateway import Model
from .local_ollama import ManagedLane, Unavailable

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


def check_host(request):
    if request.headers.getall("Host", []) != [ADDRESS]:
        raise web.HTTPForbidden()


def routes(lane, proposals):
    """Dispatch to a fixed set of local arrangers on the same inference lane."""

    async def write(request):
        check_host(request)
        if (
            request.headers.getall("Origin", []) != [f"http://{ADDRESS}"]
            or request.content_type != "application/json"
        ):
            raise web.HTTPForbidden()
        try:
            plan = await proposals[request.path](lane, await request.read())
        except (ValueError, RecursionError):
            raise web.HTTPBadRequest() from None
        except Unavailable as error:
            response = web.HTTPServiceUnavailable(text=error.problem.value, headers=HEADERS)
            if isinstance(lane, ManagedLane):
                wait = lane.stats()["retry_after_ms"]
                if wait:
                    response.headers["Retry-After"] = str(ceil(wait / 1000))
            raise response from None
        return web.json_response(plan, headers=HEADERS)

    app = web.Application(client_max_size=2048)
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
