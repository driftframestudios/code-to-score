"""Exercise failure, capacity and ownership without a live daemon or any private input."""

import asyncio
import doctest
import json
import os
import subprocess
import sys
import threading
import unittest
from unittest.mock import Mock, patch

from score import isolation_policy, sandbox

IMAGE = "sha256:" + "a" * 64
CONTAINER = "b" * 64


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(isolation_policy))
    return suite


class Policy(unittest.TestCase):
    def test_module_cli_reports_the_stopped_engine_stage_on_stderr(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "score.sandbox", "--diagnostic-log", "check", "mix"],
            env={**os.environ, "CTS_DOCKER_HOST": ""},
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("worker role=mix stage=engine outcome=stopped", result.stderr)
        self.assertIn("cleanup=not_needed", result.stderr)

    def test_local_only_identity_and_limits(self):
        for endpoint in (
            "",
            "tcp://localhost:2375",
            "ssh://remote",
            "npipe:////./pipe/other",
        ):
            with (
                patch.dict(os.environ, CTS_DOCKER_HOST=endpoint),
                self.assertRaises(sandbox.IsolationError),
            ):
                sandbox._endpoint()
        for value in ("latest", "image:dev", "registry/repo@" + IMAGE):
            with self.assertRaises(ValueError):
                isolation_policy.image_id(value)
        with sandbox._admit("mix"), sandbox._admit("phrase"), sandbox._admit("model"):
            for kind in ("mix", "model"):
                with self.assertRaises(sandbox.IsolationError), sandbox._admit(kind):
                    self.fail("A full lane admitted more work.")

    def test_denied_mount_or_missing_limit_stops_before_start(self):
        p = sandbox.POLICIES["phrase"]
        host = {
            "Binds": [],
            "Devices": [],
            "Privileged": False,
            "CapAdd": [],
            "PidMode": "",
            "CapDrop": ["ALL"],
            "NetworkMode": "none",
            "IpcMode": "none",
            "ReadonlyRootfs": True,
            "Tmpfs": {"/tmp": sandbox.SCRATCH},
            "SecurityOpt": ["no-new-privileges=true"],
            "Memory": p.memory << 20,
            "MemorySwap": p.memory << 20,
            "NanoCpus": 500000000,
            "PidsLimit": p.pids,
            "LogConfig": {"Type": "none"},
        }
        config = {
            "Labels": {sandbox.LABEL: sandbox.version("phrase")},
            "User": "65534:65534",
            "Entrypoint": [sandbox.PYTHON],
        }
        record = {
            "Image": IMAGE,
            "Name": "/job",
            "Config": config,
            "HostConfig": host,
            "Mounts": [],
        }
        sandbox._verify(record, IMAGE, "phrase", "job")
        for change in (
            {"Mounts": ["host"]},
            {"HostConfig": host | {"NanoCpus": 0}},
            {"HostConfig": host | {"NetworkMode": "host"}},
            {"Image": "wrong"},
        ):
            with self.assertRaises(sandbox.IsolationError):
                sandbox._verify(record | change, IMAGE, "phrase", "job")

    def test_reap_only_an_expired_owned_identity(self):
        engine = sandbox.Engine.__new__(sandbox.Engine)
        old, live = "cts-" + "0" * 32, "cts-" + "1" * 32
        engine.run = Mock(
            side_effect=[f"{CONTAINER} 1 {old}\n{'c' * 64} 4102444800 {live}", "", "", ""]
        )
        self.assertEqual(engine.reconcile(), 1)
        self.assertEqual(
            engine.run.call_args_list[1].args, ("rm", "--force", "--volumes", CONTAINER)
        )
        self.assertEqual(engine.run.call_count, 4)


class Jobs(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.engine = Mock()
        self.enterContext(patch.object(sandbox, "Engine", return_value=self.engine))
        self.enterContext(patch.dict(os.environ, CTS_PHRASE_IMAGE=IMAGE))
        self.enterContext(patch.object(sandbox, "_UNCERTAIN", threading.Event()))
        self.spawn = self.enterContext(patch.object(asyncio, "create_subprocess_exec"))
        self.config = json.dumps({"Labels": {sandbox.LABEL: sandbox.version("phrase")}})

    async def test_missing_image_stops_before_start_and_keeps_errors_private(self):
        self.engine.run.side_effect = OSError("synthetic marker")
        with (
            self.assertRaises(sandbox.IsolationError) as stopped,
            self.assertLogs("score.sandbox") as logs,
        ):
            async with sandbox.job("phrase"):
                self.fail("Unexpected dispatch.")
        self.assertIn("stage=image_inspection outcome=stopped cleanup=not_needed", logs.output[0])
        self.assertNotIn("marker", str(stopped.exception) + str(logs.output))
        self.spawn.assert_not_awaited()

    async def test_aborted_create_waits_for_identity_before_cleanup(self):
        started, finish = threading.Event(), threading.Event()

        def run(command, *args):
            if command == "image":
                return self.config
            if command == "create":
                started.set()
                finish.wait(3)
                return CONTAINER
            return "[{}]"

        self.enterContext(patch.object(sandbox, "_verify"))
        self.engine.command, self.engine.options = ["fixture"], {}
        self.engine.run.side_effect = run
        task = asyncio.create_task(sandbox.check("phrase"))
        self.assertTrue(await asyncio.to_thread(started.wait, 2))
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        finish.set()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.engine.remove.call_args.args[0], CONTAINER)
        self.spawn.assert_not_awaited()

    async def test_uncertain_cleanup_blocks_next_launch(self):
        self.engine.run.side_effect = [self.config, CONTAINER, OSError()]
        self.engine.remove.side_effect = OSError("synthetic marker")
        with (
            self.assertRaisesRegex(sandbox.IsolationError, "Cleanup"),
            self.assertLogs("score.sandbox") as logs,
        ):
            await sandbox.check("phrase")
        self.assertIn("stage=configured_policy outcome=stopped cleanup=review", logs.output[0])
        self.assertNotIn("marker", str(logs.output))
        with self.assertRaisesRegex(sandbox.IsolationError, "cleanup"):
            await sandbox.check("mix")
        self.assertEqual(self.engine.run.call_count, 3)
        self.spawn.assert_not_awaited()

    async def test_overlong_or_unterminated_output_cannot_be_a_reply(self):
        policy = isolation_policy.POLICIES["phrase"]
        for body in (b"x" * policy.response + b"\n", b"partial"):
            child = Mock()
            child.stdout = asyncio.StreamReader(limit=policy.response)
            child.stdout.feed_data(body)
            child.stdout.feed_eof()
            with self.assertRaises(sandbox.IsolationError):
                await sandbox.Channel(child, policy).read()
