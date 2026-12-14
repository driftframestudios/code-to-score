"""Serve one in-memory studio player on the loopback interface."""

from math import ceil

from aiohttp import web

from .gateway import Model
from .local_ollama import ManagedLane, Unavailable

HOST = "127.0.0.1"
PORT = 8765


def application(lane, desk, propose, endpoint):
    html = desk(local=True)
    address = f"{HOST}:{PORT}"
    headers = {
        "Cache-Control": "no-store",
        "Content-Security-Policy": "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
    }

    async def index(request):
        if request.host != address:
            raise web.HTTPForbidden()
        return web.Response(
            body=html, content_type="text/html", charset="utf-8", headers=headers
        )

    async def write(request):
        if (
            request.host != address
            or request.headers.get("Origin") != f"http://{address}"
            or request.content_type != "application/json"
        ):
            raise web.HTTPForbidden()
        try:
            plan = await propose(lane, await request.read())
        except (ValueError, RecursionError):
            raise web.HTTPBadRequest() from None
        except Unavailable as error:
            response = web.HTTPServiceUnavailable(text=error.problem.value, headers=headers)
            if isinstance(lane, ManagedLane):
                wait = lane.stats()["retry_after_ms"]
                if wait:
                    response.headers["Retry-After"] = str(ceil(wait / 1000))
            raise response from None
        return web.json_response(plan, headers=headers)

    app = web.Application(client_max_size=2048)
    app.router.add_get("/", index)
    app.router.add_post(endpoint, write)
    return app


def serve(desk, propose, endpoint):
    web.run_app(
        application(ManagedLane(Model()), desk, propose, endpoint),
        host=HOST,
        port=PORT,
        handler_cancellation=True,
        access_log=None,
    )
