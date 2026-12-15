"""Exercise the shared budget on a real in-process mix server with a synthetic model."""

import asyncio
import doctest
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from score import producer
from score.inference.models import Model, Presets
from score.inference.protocol import ReplyError, Unavailable
from score.mcp_mix import parse_mix


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(producer))
    return tests


class Admission(unittest.IsolatedAsyncioTestCase):
    async def test_an_extra_worker_stops_before_it_can_dispatch(self):
        turn = producer.Turn(asyncio.get_running_loop().time() + 30)
        for kind in ("tool", "tool", "model", "model", "tool"):
            turn.reserve(kind)
        for kind in ("model", "tool"):
            with self.assertRaises(Unavailable) as stopped:
                turn.reserve(kind)
            self.assertEqual(stopped.exception.code, "exhausted")
        self.assertEqual((turn.models, turn.tools), (2, 3))


@unittest.skipUnless(
    find_spec("mcp") and find_spec("langchain_ollama"), "Use local and mcp extras"
)
class Producer(unittest.IsolatedAsyncioTestCase):
    query = "call=036&reply=Ripple&palette=Velvet&bassline=Two-step"

    def setUp(self):
        self.lane = SimpleNamespace(
            model=Model(),
            run=AsyncMock(
                side_effect=[
                    SimpleNamespace(content='{"reply":"Space"}'),
                    SimpleNamespace(content='{"groove":"Half-time"}'),
                ]
            ),
        )
        self.active = self.enterContext(
            patch.object(producer, "load", return_value=Presets().select(self.lane.model))
        )

    async def test_approved_groove_keeps_the_bass_and_costs_one_more_choice(self):
        async def review(offer):
            self.assertEqual(self.lane.run.await_count, 1)
            self.assertEqual(offer.backing, "drums")
            self.assertEqual(offer.original.slots, (1, 2, 4, 5, 7))
            self.assertEqual(offer.proposed.slots, (7,))
            return "groove"

        result = await producer.produce(self.query, "space", lane=self.lane, listen=review)
        self.assertEqual((result["models"], result["tools"]), (2, 3))
        self.assertEqual(
            parse_mix(result["link"]),
            parse_mix(self.query) | {"reply": "Space", "groove": "Half-time"},
        )
        self.assertEqual(self.lane.run.await_count, 2)
        for call in self.lane.run.await_args_list:
            self.assertLessEqual(call.kwargs["seconds"], 15)
            self.assertNotIn("Velvet", str(call.args[0]))

    async def test_a_muted_reply_one_gap_or_one_fit_spends_zero_generations(self):
        for query in ("call=0123456", "call=036&mute=00001", "call=036&reply=Space"):
            result = await producer.produce(query, "space", lane=self.lane)
            self.assertEqual(result["status"], "ask_musician")
            self.assertEqual(parse_mix(result["link"]), parse_mix(query))
        result = await producer.produce("call=036", "space", lane=self.lane)
        self.assertEqual(result["answer_slots"], [7])
        self.lane.run.assert_not_awaited()

    async def test_replacing_the_model_while_listening_stops_the_second_call(self):
        async def switch(offer):
            self.active.return_value = Presets().select(Model("other:3b", "a" * 64))
            return "groove"

        with self.assertRaises(Unavailable) as failed:
            await producer.produce(self.query, "space", lane=self.lane, listen=switch)
        self.assertEqual(failed.exception.code, "changed")
        self.lane.run.assert_awaited_once()

    async def test_the_listener_resumes_under_the_original_deadline(self):
        # Let the turn expire at the decision without sleeping in the test.
        async def late(offer):
            turn.deadline = 0
            return "groove"

        turn = producer.Turn(asyncio.get_running_loop().time() + 30)
        with (
            patch.object(producer, "Turn", return_value=turn),
            self.assertRaises(TimeoutError),
        ):
            await producer.produce(self.query, "space", lane=self.lane, listen=late)
        self.assertEqual((turn.models, turn.tools), (1, 2))
        self.lane.run.assert_awaited_once()

    async def test_an_unlisted_choice_never_reaches_the_listener(self):
        self.lane.run.side_effect = [SimpleNamespace(content='{"reply":"Ripple"}')]
        review = AsyncMock()
        with self.assertRaises(ReplyError):
            await producer.produce(self.query, "space", lane=self.lane, listen=review)
        self.lane.run.assert_awaited_once()
        review.assert_not_awaited()
