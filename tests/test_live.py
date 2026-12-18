"""Rehearse the local studio with a temporary site and an in-memory arranger."""

import doctest
from contextlib import redirect_stderr
from io import StringIO
import json
import os
import subprocess
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock, call, patch

from score import launcher, live


def load_tests(loader, suite, _pattern):
    suite.addTests(doctest.DocTestSuite(launcher))
    return suite


# All markers are synthetic. Neither the parent environment nor its contents are logged.
MARKERS = {
    key: "fixture"
    for key in (
        "DUMMY_CREDENTIAL",
        "HTTP_PROXY",
        "https_proxy",
        "SSH_AUTH_SOCK",
        "DOCKER_HOST",
        "HOME",
        "USERPROFILE",
        "PYTHONPATH",
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PATH",
        "LD_PRELOAD",
        "DYLD_INSERT_LIBRARIES",
        "OLLAMA_ORIGINS",
        "OLLAMA_MODELS",
    )
}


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
        binary = Path.cwd().parent / "installed/ollama"
        models = Path.cwd().parent / "account/.ollama/models"
        with (
            patch.dict(os.environ, MARKERS, clear=True),
            patch.object(launcher, "listening", side_effect=[True, False, True]),
            patch.object(launcher, "installed_ollama", return_value=binary) as lookup,
            patch.object(launcher, "_model_store", return_value=models),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            with launcher.local_runner("MLX"), launcher.local_runner("Ollama"):
                spawn.assert_not_called()
                lookup.assert_not_called()
            child = spawn.return_value
            child.poll.return_value = None
            with self.assertRaises(KeyboardInterrupt), launcher.local_runner("Ollama"):
                self.assertEqual(spawn.call_args.args[0], [binary, "serve"])
                work = Path(spawn.call_args.kwargs["cwd"])
                self.assertTrue(work.is_dir())
                self.assertFalse(work.is_relative_to(live.ROOT))
                env = spawn.call_args.kwargs["env"]
                self.assertEqual(env["OLLAMA_HOST"], "127.0.0.1:11434")
                self.assertEqual(env["OLLAMA_NO_CLOUD"], "1")
                self.assertEqual(env["OLLAMA_MODELS"], str(models))
                self.assertEqual(env.get("HOME", env.get("USERPROFILE")), str(work))
                self.assertNotIn("fixture", env.values())
                raise KeyboardInterrupt
            child.terminate.assert_called_once()
            child.wait.assert_called_once()
            self.assertFalse(work.exists())

    def test_a_search_path_or_redirect_cannot_supply_the_executable(self):
        folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        decoy = folder / ("ollama.exe" if os.name == "nt" else "ollama")
        decoy.touch(mode=0o700)
        approved = folder / "bin" / decoy.name
        with (
            patch.dict(os.environ, {"PATH": str(folder)}),
            patch.object(launcher, "_installations", return_value=[approved]),
        ):
            self.assertIsNone(launcher.installed_ollama())
            self.assertFalse(launcher._reviewed_target(approved, decoy))
            approved.parent.mkdir()
            approved.touch(mode=0o700)
            self.assertEqual(launcher.installed_ollama(), approved)

    def test_windows_uses_system_directories_and_a_private_profile(self):
        windows = PureWindowsPath("C:/Windows")
        home = "C:/work"
        with (
            patch.dict(os.environ, {**MARKERS, "SYSTEMROOT": "fixture"}),
            patch.object(launcher, "_windows_folder", return_value=windows),
            patch.object(os, "name", "nt"),
        ):
            env = launcher.child_environment(home)
        self.assertEqual(env["SystemRoot"], str(windows))
        self.assertEqual(env["PATH"], str(windows / "System32"))
        self.assertEqual(
            {v for k, v in env.items() if k not in {"SystemRoot", "PATH"}}, {home}
        )

    def test_failed_start_or_interrupted_readiness_releases_scratch(self):
        with (
            patch.dict(os.environ, {"OLLAMA_API_KEY": ""}),
            patch.object(launcher, "installed_ollama", return_value=sys.executable),
            patch.object(
                launcher, "listening", side_effect=[False, False, KeyboardInterrupt]
            ),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            child = spawn.return_value
            child.poll.return_value = None
            spawn.side_effect = [OSError(), child]
            with launcher.local_runner("Ollama"):
                pass
            child.terminate.assert_not_called()
            with self.assertRaises(KeyboardInterrupt), launcher.local_runner("Ollama"):
                self.fail("Readiness was interrupted.")
            child.terminate.assert_called_once()
            child.wait.assert_called_once()
            for attempt in spawn.call_args_list:
                self.assertFalse(Path(attempt.kwargs["cwd"]).exists())

    def test_interrupted_shutdown_forces_a_final_bounded_wait(self):
        process = Mock()
        process.poll.return_value = None
        process.wait.side_effect = [KeyboardInterrupt, 0]
        with self.assertRaises(KeyboardInterrupt):
            launcher._stop(process)
        self.assertEqual(
            process.mock_calls,
            [
                call.poll(),
                call.terminate(),
                call.wait(timeout=5),
                call.kill(),
                call.wait(timeout=5),
            ],
        )


class LocalBuild(unittest.TestCase):
    def test_build_and_room_get_only_the_checkout_and_private_scratch(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        work = Path(self.enterContext(launcher.private_directory("studio-test-")))
        # Exercise the same child and nested "-m" import decisions as score.home.
        (root / "score").mkdir()
        (root / "score/__init__.py").touch()
        (root / "score/home.py").write_text(
            "import subprocess, sys\n"
            "from .room import check\n"
            "def build(local=False):\n"
            "    check()\n"
            "    subprocess.run([sys.executable, '-B', '-m', 'score.room'], check=True)\n"
        )
        (root / "score/room.py").write_text(
            "import os, sys\n"
            "from pathlib import Path\n"
            "def check():\n"
            "    assert 'fixture' not in os.environ.values()\n"
            "    assert sys.flags.no_user_site and sys.flags.safe_path\n"
            "    assert Path.home() == Path.cwd()\n"
            "    assert os.environ['PYTHONPATH'] == str(Path(__file__).parents[1])\n"
            "if __name__ == '__main__':\n"
            "    check()\n"
            "    Path('finished').touch()\n"
        )
        (work / "score.py").write_text("raise AssertionError('working directory import')")
        with (
            patch.dict(os.environ, MARKERS),
            patch.object(live, "ROOT", root),
            patch.object(live, "local_pages"),
        ):
            live.build_site(work, recorded_only=True)
        self.assertTrue((work / "finished").exists())


@unittest.skipUnless(
    find_spec("aiohttp") and find_spec("langchain_ollama"),
    "Use the optional local studio environment.",
)
class LiveStudio(unittest.IsolatedAsyncioTestCase):
    def test_an_interrupted_build_cannot_start_a_runner_or_serve_partial_pages(self):
        from score import studio_server

        with (
            patch.object(sys, "argv", ["score.live"]),
            patch.object(studio_server, "start") as start,
            patch.object(live, "local_runner") as runner,
            patch.object(live, "application") as app,
            patch.object(subprocess, "run", side_effect=KeyboardInterrupt) as build,
            self.assertRaises(KeyboardInterrupt),
        ):
            start.return_value.lane.model.provider = "Ollama"
            live.main()
        app.assert_not_called()
        runner.assert_not_called()
        self.assertFalse(Path(build.call_args.kwargs["cwd"]).exists())

    def test_build_diagnostics_report_the_stage_without_logging_the_child_command(self):
        from score import studio_server

        for enabled in (False, True):
            flags = ["--diagnostic-log"] if enabled else []
            trace = StringIO()
            argv = ["score.live", "--recorded-only", "--no-browser", *flags]
            with (
                self.subTest(enabled=enabled),
                patch.object(sys, "argv", argv),
                patch.object(live, "build_site", side_effect=subprocess.CalledProcessError(
                    1, ["synthetic-private-command"]
                )),
                patch.object(studio_server, "run") as serve,
                redirect_stderr(trace),
                self.assertRaisesRegex(SystemExit, "Python build stopped") as exit_info,
            ):
                live.main()
            serve.assert_not_called()
            self.assertEqual("stage=build outcome=child_stopped" in trace.getvalue(), enabled)
            self.assertNotIn("synthetic-private-command", trace.getvalue() + str(exit_info.exception))

    def players(self):
        site = Path(self.enterContext(TemporaryDirectory()))
        for name in live.EXPORTS:
            path = site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name, encoding="utf8")
        (site / "preview.wav").write_bytes(b"private rehearsal")
        return site

    def test_recorded_only_skips_preferences_discovery_and_all_dispatch_routes(self):
        from score import studio_server

        with (
            patch.object(sys, "argv", ["score.live", "--recorded-only", "--no-browser"]),
            patch.object(studio_server, "start") as start,
            patch.object(live, "local_runner") as runner,
            patch.object(launcher, "listening") as check,
            patch.object(live, "build_site", return_value=self.players()) as build,
            patch.object(studio_server, "run") as serve,
        ):
            live.main()
        start.assert_not_called()
        check.assert_not_called()
        runner.assert_not_called()
        self.assertTrue(build.call_args.kwargs["recorded_only"])
        app = serve.call_args.args[0]
        self.assertIn("/developer#setup-help", serve.call_args.kwargs["first_action"])
        self.assertEqual({route.method for route in app.router.routes()}, {"GET", "HEAD"})
        paths = {resource.canonical for resource in app.router.resources()}
        self.assertTrue(
            {"/", "/freeplay", "/duet", "/voicing", "/home-audio/57.wav", "/runbooks/isolation"} <= paths
        )
        self.assertFalse(
            paths & {"/models", "/diagnostics", "/compare", "/compose", "/arrange"}
        )

    def test_only_default_mode_can_start_ollama_and_all_live_modes_keep_the_lane(self):
        from score import studio_server

        for flags in ([], ["--no-runner"], ["--isolated-model"]):
            with (
                self.subTest(flags=flags),
                patch.object(sys, "argv", ["score.live", *flags, "--no-browser"]),
                patch.object(studio_server, "start") as start,
                patch.object(live, "local_runner") as runner,
                patch.object(live, "build_site", return_value=self.players()) as build,
                patch.object(studio_server, "run") as serve,
            ):
                start.return_value.lane.model.provider = "Ollama"
                live.main()
                self.assertFalse(build.call_args.kwargs["recorded_only"])
                if flags == ["--isolated-model"]:
                    start.assert_called_once_with(isolated_model=True)
                else:
                    start.assert_called_once_with()
                if flags:
                    runner.assert_not_called()
                else:
                    runner.assert_called_once_with("Ollama")
                app = serve.call_args.args[0]
                paths = {
                    r.resource.canonical for r in app.router.routes() if r.method == "POST"
                }
                self.assertEqual(
                    paths,
                    {"/models", "/compose", "/duet", "/compare", "/voicing", "/arrange"},
                )

    async def test_open_a_player_then_share_the_lane_only_for_local_requests(self):
        from aiohttp import web
        from aiohttp.test_utils import make_mocked_request

        from score.studio_server import ADDRESS

        site = self.players()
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
