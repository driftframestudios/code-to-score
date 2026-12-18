"""Exercise the caller's decisions with two instruments and in-memory runners."""

import asyncio
import doctest
import json
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from score.inference import models
from score.inference.models import Model, Presets

LOCAL = find_spec("langchain_ollama")


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(models))
    if LOCAL:
        from score.inference import session

        suite.addTests(doctest.DocTestSuite(session))
    return suite


@unittest.skipUnless(LOCAL, "Use the local extra for synthetic runner checks")
class LocalStudio(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        from score.inference import session
        from score.inference.providers import Candidate

        self.path = Path(self.enterContext(TemporaryDirectory())) / "models.json"
        self.a = Model("keys:3b", "a" * 64)
        self.b = Model("studio/kit:2b", "b" * 64)
        self.rows = [Candidate(m, 2 << 30) for m in (self.a, self.b)]
        self.plans = {
            self.a: {
                "harmony": "Sunrise",
                "groove": "House",
                "direction": "up",
                "reply": "Space",
            },
            self.b: {
                "harmony": "Undertow",
                "groove": "Two-step",
                "direction": "down",
                "reply": "Ripple",
            },
        }
        self.calls = []
        self.session = session

        def make(model):
            async def run(prompt, schema, **kw):
                self.calls.append((model.name, prompt))
                return SimpleNamespace(content=json.dumps(self.plans[model]))

            return SimpleNamespace(model=model, run=run)

        self.desk = session.Studio(
            Presets(), path=self.path, factory=make, scan=AsyncMock(return_value=self.rows)
        )

    def command_for(self, model):
        return json.dumps(
            {
                "action": "test",
                "ticket": self.desk.ticket,
                "provider": model.provider,
                "profile": model.profile,
                "id": model.key,
                "identity": model.digest,
            }
        )

    async def test_replace_only_after_a_valid_phrase_and_expire_old_tabs(self):
        old = self.command_for(self.b)
        active = await self.desk.command(self.command_for(self.a))
        self.assertEqual(active["demo"]["plan"]["reply"], "Space")
        with self.assertRaises(self.session.Unavailable):
            await self.desk.command(old)
        self.assertEqual(len(self.calls), 1)
        self.plans[self.b]["direction"] = "diagonal"
        with self.assertRaises(ValueError):
            await self.desk.command(self.command_for(self.b))
        self.assertEqual(models.load(self.path), Presets().select(self.a))
        self.assertEqual(self.desk.lane.model, self.a)
        self.assertNotIn("Glass", self.path.read_text())

    async def test_cancel_during_soundcheck_retains_the_playing_selection(self):
        started = asyncio.Event()

        async def wait(*args, **kwargs):
            started.set()
            await asyncio.Future()

        with patch.object(self.session, "timed", wait):
            turn = asyncio.create_task(self.desk.command(self.command_for(self.a)))
            await started.wait()
            turn.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await turn
        self.assertFalse(self.path.exists())
        await self.desk.command(self.command_for(self.b))
        self.assertEqual(self.desk.lane.model, self.b)

    async def test_stalled_second_model_releases_the_session_for_the_next_take(self):
        for model in self.plans:
            await self.desk.command(self.command_for(model))
        request = json.dumps(
            {
                "action": "compare",
                "ticket": self.desk.ticket,
                "request": self.session.DEMO,
                "owners": {"A": self.a.key, "B": self.b.key},
            }
        )
        attempted = []

        async def stall(lane, _request):
            attempted.append(lane.model)
            if lane.model == self.b:
                await asyncio.Future()
            return {"plan": self.plans[lane.model]}

        # Expire at the first suspension. A completes before B waits.
        with (
            patch.object(self.session, "GROUP_SECONDS", 0),
            patch.object(self.session, "timed", stall),
            self.assertRaises(TimeoutError),
        ):
            await self.desk.command(request)
        self.assertEqual(attempted, [self.a, self.b])
        self.assertEqual(self.desk.lane.model, self.b)
        retry = await self.desk.command(request)
        self.assertEqual([r["plan"]["reply"] for r in retry["takes"]], ["Space", "Ripple"])

    async def test_compare_identical_prompts_then_mix_one_choice_per_part(self):
        for model in self.plans:
            await self.desk.command(self.command_for(model))
        self.calls.clear()
        a, b = self.a.key, self.b.key

        async def ask(action, **owners):
            return await self.desk.command(
                json.dumps(
                    {
                        "action": action,
                        "owners": owners,
                        "request": self.session.DEMO,
                        "ticket": self.desk.ticket,
                    }
                )
            )

        result = await ask("compare", A=a, B=b)
        self.assertEqual([r["plan"]["reply"] for r in result["takes"]], ["Space", "Ripple"])
        self.assertEqual(self.calls[0][1], self.calls[1][1])
        self.calls.clear()
        plan = await ask("ensemble", harmony=a, bass=b, groove=a, direction=a, reply=b)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(
            plan["mix"],
            {
                **self.plans[self.a],
                "palette": "Glass",
                "bass": "Two-step",
                "reply": "Ripple",
            },
        )
        first = await ask("lead", A=a, B=b)
        self.assertEqual(first["part"], {"direction": "up", "reply": "Space"})
        second = await ask("backing", A=a, B=b)
        self.assertEqual(second["part"], {"harmony": "Undertow", "groove": "Two-step"})
        with self.assertRaises(ValueError):
            await ask("compare", A=a, B="unknown")


@unittest.skipUnless(LOCAL, "Use the local extra for in-memory HTTP")
class Catalog(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        import httpx

        from score import local_ollama as local

        self.local = local
        self.enterContext(patch.dict("os.environ", OLLAMA_API_KEY=""))
        self.transport = httpx.MockTransport(self.response)
        self.n = 0
        self.asked = []
        self.answer = '{"source_bar":89}'
        self.trip = None
        self.revision = "r1"
        self.name = "band/keys"

    async def response(self, request):
        import httpx

        path = request.url.path
        self.assertEqual(request.url.host, "127.0.0.1")
        self.assertNotIn("authorization", request.headers)
        self.n += 1
        if path == "/api/v1/models":
            data = {
                "models": [
                    {
                        "type": "llm",
                        "key": self.name,
                        "size_bytes": 2 << 30,
                        "max_context_length": 8192,
                    }
                ]
            }
        elif path == "/v1/models":
            if self.trip:
                asyncio.get_running_loop().call_soon(self.trip)
            data = {"data": [{"id": self.name, "created": self.n, "root": self.revision}]}
        else:
            self.assertEqual(path, "/v1/chat/completions")
            self.asked.append(json.loads(request.content))
            data = {
                "model": self.name,
                "usage": {"prompt_tokens": 100, "completion_tokens": 7},
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": self.answer},
                    }
                ],
            }
        return httpx.Response(200, stream=httpx.ByteStream(json.dumps(data).encode()))

    async def play(self, runner, check=None):
        from score.gateway import schema

        return await runner.run([("human", "Choose one bar.")], schema((89,)), check=check)

    async def runner(self, provider):
        (row,) = await self.local.discover(provider, "Standard", self.transport)
        return self.local.ManagedLane(row.model, transport=self.transport)

    async def test_schema_and_identity_on_each_server(self):
        for provider in ("LM Studio", "llama.cpp", "MLX", "vLLM"):
            runner = await self.runner(provider)
            self.assertEqual((await self.play(runner)).content, self.answer)
            self.assertEqual("response_format" in self.asked[-1], provider != "MLX")
        self.answer = '{"source_bar":true}'
        with self.assertRaises(self.local.Unavailable):
            await self.play(runner)
        self.revision = "different"
        self.asked.clear()
        with self.assertRaises(self.local.Unavailable):
            await self.play(runner)
        self.assertEqual(self.asked, [])

    async def test_long_brief_keeps_the_drop_schema_within_the_local_budget(self):
        from score import directions, freeplay

        self.name = "a" * 160
        plan = {k: v[-1] for k, v in directions.FIGURE.items()}
        self.answer = json.dumps(plan)
        section = {
            "intent": "transition",
            "tape": "velvet-hours",
            "style": "Ambient trap",
            "meter": "6/8",
            "bars": 16,
            "bpm": 132,
            "seed": 65535,
        }
        request = {
            "brief": "𝄞" * 180,
            "palette": "Afterglow",
            "call": list(range(7)),
            "song": section,
        }
        propose = directions.composer(freeplay.propose)
        for provider in ("LM Studio", "MLX"):
            with self.subTest(provider=provider):
                lane = await self.runner(provider)
                self.assertEqual(
                    await propose(lane, json.dumps(request, ensure_ascii=False)), plan
                )
                body = self.asked[-1]
                self.assertIn(request["brief"], body["messages"][-1]["content"])
                if provider == "MLX":
                    self.assertIn("Glass cascade", body["messages"][-1]["content"])
                else:
                    properties = body["response_format"]["json_schema"]["schema"][
                        "properties"
                    ]
                    self.assertEqual(properties["length"]["enum"], [1, 2, 4])

        # With four-byte characters and the longest model alias, the complete
        # schema and final arpeggio must still fit the runner's wire budget.
        turn = {
            "version": 1, "bars": 4, "sound": "Pressure wave", "route": "Auto",
            "pulse": "3-3-2", "fill": "Triplet", "suggested": "Trading places",
            "bass": False, "callOn": False, "silence": False, "arp": "16-01213212",
        }
        request["song"] = {
            "intent": "drop", "style": "Half-time", "meter": "4/4", "bars": 8,
            "bpm": 120, "seed": 65535, "drums": True, "turn": turn, "tonic": "Fs",
            "mode": "Mixolydian", "harmony": "Turnaround", "direction": "bounce",
            "reply": "Offbeats",
        }
        choices = directions.drop_choices(True) | directions.turn_options(turn)
        plan = {k: v[-1] for k, v in choices.items()}
        self.answer = json.dumps(plan)
        lane = await self.runner("MLX")
        actual = await propose(lane, json.dumps(request, ensure_ascii=False))
        self.assertEqual(actual, plan)
        system, user = self.asked[-1]["messages"]
        self.assertIn(directions.EFFECTS["Roll"], system["content"])
        self.assertIn(request["brief"], user["content"])
        self.assertIn("Reverse bloom", user["content"])

    async def test_duplicate_ids_and_withdrawal_before_dispatch(self):
        from score.inference.providers import candidates

        rows = [
            {"key": "kit", "type": "embedding"},
            {"key": "kit", "type": "llm", "size_bytes": 2048},
        ]
        for order in (rows, rows[::-1]):
            self.assertEqual(candidates(order, "LM Studio", "Standard"), [])
        runner = await self.runner("vLLM")
        withdrawn = asyncio.Event()
        self.trip = withdrawn.set
        with self.assertRaises(self.local.Unavailable):
            await self.play(runner, lambda: not withdrawn.is_set())
        self.assertFalse(self.asked)
        self.assertEqual(runner.stats()["pending"], 0)
