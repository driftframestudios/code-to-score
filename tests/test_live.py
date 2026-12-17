"""Rehearse the local studio with a temporary site and an in-memory arranger."""

import json
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from score import launcher, live


class LocalRunner(unittest.TestCase):
    def test_a_declined_mac_launch_leaves_the_selected_port_ready_to_copy(self):
        url = "http://127.0.0.1:8766/"
        with (
            patch.object(launcher.sys, "platform", "darwin"),
            patch.object(launcher.subprocess, "run") as launch,
            patch("builtins.print") as notice,
        ):
            launch.return_value.returncode = 1
            launcher.open_studio(url)
            self.assertEqual(launch.call_args.args[0], ["/usr/bin/open", url])
            self.assertIn(url, notice.call_args.args[0])
            notice.reset_mock()
            launch.return_value.returncode = 0
            launcher.open_studio(url)
            notice.assert_not_called()

    def test_reuse_a_running_service_and_reap_only_our_own_child(self):
        with (
            patch.dict(launcher.os.environ, {"OLLAMA_API_KEY": "", "OLLAMA_ORIGINS": "*"}),
            patch.object(launcher, "listening", side_effect=[True, False, True]),
            patch.object(launcher.shutil, "which", return_value="/installed/ollama"),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            with launcher.local_runner("MLX"), launcher.local_runner("Ollama"):
                spawn.assert_not_called()
            child = spawn.return_value
            child.poll.return_value = None
            with self.assertRaises(KeyboardInterrupt), launcher.local_runner("Ollama"):
                env = spawn.call_args.kwargs["env"]
                self.assertEqual(env["OLLAMA_HOST"], "127.0.0.1:11434")
                self.assertEqual(env["OLLAMA_NO_CLOUD"], "1")
                self.assertNotIn("OLLAMA_ORIGINS", env)
                raise KeyboardInterrupt
            child.terminate.assert_called_once()
            child.wait.assert_called_once()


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
        lane = AsyncMock()
        lane.run.return_value = {"choice": "mirror"}

        async def play(runner, raw):
            return await runner.run(raw)

        choose = AsyncMock(side_effect=play)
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
        self.assertIsInstance(await visit("GET", "/robots.txt"), web.FileResponse)
        self.assertIsInstance(await visit("GET", "/llms.txt"), web.FileResponse)
        legacy = await visit("GET", "/duet.html?call=136&palette=Halo")
        self.assertEqual(
            (legacy.status, legacy.headers["Location"]),
            (308, "/duet?call=136&palette=Halo"),
        )
        self.assertIsInstance(await visit("GET", "/duet"), web.FileResponse)
        with self.assertRaises(web.HTTPNotFound):
            await visit("GET", "/preview.wav")
        headers = {"Content-Type": "application/json"}
        denied = await visit("POST", "/compose", **headers)
        self.assertEqual(denied.status, 403)
        choose.assert_not_awaited()

        headers["Origin"] = f"http://{ADDRESS}"
        for endpoint in ("/compose", "/duet"):
            response = await visit("POST", endpoint, **headers)
            self.assertEqual(response.status, 200)
            lane.run.assert_awaited_once_with(b"{}")
            lane.run.reset_mock()

        async def cycle(runner, raw):
            await runner.run(raw)
            return await runner.run(raw)

        choose.side_effect = cycle
        stopped = await visit("POST", "/duet", **headers)
        self.assertEqual(stopped.status, 503)
        self.assertEqual(json.loads(stopped.text)["code"], "exhausted")
        lane.run.assert_awaited_once_with(b"{}")
        choose.side_effect = play
        self.assertEqual((await visit("POST", "/duet", **headers)).status, 200)
