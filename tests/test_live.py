"""Rehearse the local studio with a temporary site and an in-memory arranger."""

import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from score import live


@unittest.skipUnless(
    find_spec("aiohttp") and find_spec("langchain_ollama"),
    "Use the optional local studio environment.",
)
class LiveStudio(unittest.IsolatedAsyncioTestCase):
    async def test_open_a_player_then_share_the_lane_only_for_local_requests(self):
        from aiohttp import web
        from aiohttp.test_utils import make_mocked_request

        from score.studio_server import ADDRESS

        site = Path(self.enterContext(TemporaryDirectory()))
        for name in live.EXPORTS:
            path = site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name, encoding="utf8")
        (site / "preview.wav").write_bytes(b"private rehearsal")
        lane = object()
        choose = AsyncMock(return_value={"choice": "mirror"})
        with patch("score.freeplay.propose", choose), patch("score.duet.reply", choose):
            app = live.application(site, lane)

        async def visit(method, path, **headers):
            request = make_mocked_request(
                method, path, headers={"Host": ADDRESS, **headers}
            )
            request.read = AsyncMock(return_value=b"{}")
            route = await app.router.resolve(request)
            return await route.handler(request)

        self.assertIsInstance(await visit("GET", "/"), web.FileResponse)
        with self.assertRaises(web.HTTPNotFound):
            await visit("GET", "/preview.wav")
        headers = {"Content-Type": "application/json"}
        with self.assertRaises(web.HTTPForbidden):
            await visit("POST", "/compose", **headers)
        choose.assert_not_awaited()

        headers["Origin"] = f"http://{ADDRESS}"
        for endpoint in ("/compose", "/duet"):
            await visit("POST", endpoint, **headers)
            choose.assert_awaited_once_with(lane, b"{}")
            choose.reset_mock()
