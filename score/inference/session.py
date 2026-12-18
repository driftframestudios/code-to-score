"""One studio owns its model selection and admits one soundcheck or ensemble at a time."""

import asyncio
import json
from contextlib import contextmanager
from secrets import token_hex
from time import monotonic

from .. import freeplay
from ..compose import distinct
from ..local_ollama import ManagedLane, discover
from .models import PROFILES, RUNTIMES, Model, load, save, suggested_profile
from .protocol import Problem, Unavailable

# Give two sequential runners their usual 15 seconds each. Extra members
# share that same listening window, even when each has its own model.
GROUP_SECONDS = 30
DEMO = {
    "call": [0, 3, 6],
    "brief": "A bright rising answer on the offbeats.",
    "palette": "Glass",
}
PARTS = ("harmony", "bass", "groove", "direction", "reply")


def public(model):
    return {
        "id": model.key,
        "label": model.label,
        "provider": model.provider,
        "profile": model.profile,
        "fingerprint": model.digest[:12],
    }


def assign(choices, owners):
    """Give the bass its own rhythm while the drummer keeps the first take.

    >>> choices = {"A": {"groove": "House"}, "B": {"groove": "Two-step"}}
    >>> assign(choices, {"bass": "B", "groove": "A"})
    {'bass': 'Two-step', 'groove': 'House'}
    """
    return {
        part: choices[owner]["groove" if part == "bass" else part]
        for part, owner in owners.items()
    }


class TurnRunner:
    """Share a finite number of generations across one request's workers.

    >>> turn = TurnRunner(None, comparison=True)
    >>> turn.remaining
    2
    >>> turn.reserve()
    >>> turn.reserve()
    >>> turn.remaining
    0
    >>> try:
    ...     turn.reserve()
    ... except Unavailable as stop:
    ...     print(stop.code)
    exhausted
    """

    def __init__(self, lane, *, comparison=False):
        self._lane = lane
        self.remaining = 2 if comparison else 1

    @property
    def model(self):
        return self._lane.model

    def stats(self):
        return self._lane.stats()

    def reserve(self):
        if self.remaining == 0:
            raise Unavailable(Problem.EXHAUSTED)
        self.remaining -= 1

    async def run(self, *args, **kwargs):
        # Sibling tasks share this turn on one event loop. Reserve before yielding.
        self.reserve()
        return await self._lane.run(*args, **kwargs)


async def timed(lane, request):
    started = monotonic()
    plan = await freeplay.propose(TurnRunner(lane), json.dumps(request))
    return dict(plan=plan, ms=round(1000 * (monotonic() - started)), **public(lane.model))


class Studio:
    def __init__(
        self,
        presets,
        *,
        path=None,
        factory=ManagedLane,
        scan=discover,
        isolated_model=False,
    ):
        self.isolated_model = isolated_model
        self.profiles = PROFILES
        if isolated_model:
            from . import isolated

            if presets.active or presets.saved:
                raise ValueError("Soundcheck the isolated model in this studio first.")
            factory, scan = isolated.IsolatedLane, isolated.scan
            self.profiles = isolated.PROFILES_IN_JOB
        self.presets = presets
        self.path = path
        self.factory = factory
        self.scan = scan
        self.ticket = token_hex(16)
        self.busy = False
        self.readers = 0
        self.lanes = {}
        default = None if isolated_model else Model()
        self.lane = self.runner(presets.find(presets.active) if presets.active else default)

    def runner(self, model):
        if model not in self.lanes:
            self.lanes[model] = self.factory(model)
        return self.lanes[model]

    def report(self):
        model = self.lane.model
        suggested = (
            next(reversed(self.profiles)) if self.isolated_model else suggested_profile()
        )
        return {
            "ticket": self.ticket,
            "pin": model.digest if model else "",
            "active": public(model)
            if model
            else {
                "label": "Isolated Ollama · choose a model",
                "provider": "Ollama",
                "profile": suggested,
            },
            "saved": [public(model) for model in self.presets.saved],
            "profiles": {name: sizes[0] for name, sizes in self.profiles.items()},
            "suggested": suggested,
            "providers": {"Ollama": RUNTIMES["Ollama"]}
            if self.isolated_model
            else RUNTIMES,
            "isolated": self.isolated_model,
        }

    @contextmanager
    def turn(self, ticket, *, exclusive=False):
        # A listening comparison can call the model twice. Keep its selection throughout.
        if ticket != self.ticket:
            raise Unavailable(Problem.CHANGED)
        if not exclusive and self.lane.model is None:
            raise Unavailable(Problem.IDENTITY)
        if self.busy or (exclusive and self.readers):
            raise Unavailable(Problem.BUSY)
        self.readers += 1
        self.busy = exclusive
        try:
            yield self.lane
        finally:
            self.readers -= 1
            self.busy = False

    async def command(self, raw):
        data = json.loads(raw, object_pairs_hook=distinct)
        if not isinstance(data, dict):
            raise ValueError("Choose a model action.")  # noqa: TRY004
        action = data.get("action")
        if action == "status" and len(data) == 1:
            return self.report()
        if action == "scan" and set(data) == {"action", "provider", "profile"}:
            provider, profile = data["provider"], data["profile"]
            if provider not in tuple(RUNTIMES) or profile not in tuple(PROFILES):
                raise ValueError
            items = await self.scan(provider, profile)
            return {
                "items": [
                    dict(**public(i.model), size=i.size, identity=i.model.digest)
                    for i in items
                ]
            }
        with self.turn(data.get("ticket"), exclusive=True):
            if action == "test" and set(data) == {
                "action",
                "ticket",
                "provider",
                "profile",
                "id",
                "identity",
            }:
                return await self.soundcheck(data)
            if action in ("compare", "ensemble", "lead", "backing") and set(data) == {
                "action",
                "ticket",
                "request",
                "owners",
            }:
                return await self.arrange(action, data["request"], data["owners"])
        raise ValueError

    async def soundcheck(self, data):
        provider, profile = data["provider"], data["profile"]
        if provider not in tuple(RUNTIMES) or profile not in tuple(PROFILES):
            raise ValueError
        for item in await self.scan(provider, profile):
            model = item.model
            if model.key == data["id"] and model.digest == data["identity"]:
                item.capacity()
                break
        else:
            raise Unavailable(Problem.IDENTITY)
        candidate = self.factory(model)
        demo = await timed(candidate, DEMO)
        # Leave the previous selection intact on cancellation, disk failure or stale data.
        await asyncio.sleep(0)
        updated = self.presets.select(model)
        if not self.isolated_model:
            try:
                if load(self.path) != self.presets:
                    raise Unavailable(Problem.CHANGED)
                save(updated, self.path)
            except (ValueError, OSError):
                raise Unavailable(Problem.STORAGE) from None
        self.presets = updated
        self.lane = candidate
        self.lanes = {m: v for m, v in self.lanes.items() if m in updated.saved}
        self.lanes[model] = candidate
        self.ticket = token_hex(16)
        return {**self.report(), "demo": demo, "call": DEMO["call"]}

    async def arrange(self, action, request, owners):
        request = freeplay.read_request(json.dumps(request))
        parts = PARTS if action == "ensemble" else ("A", "B")
        if type(owners) is not dict or set(owners) != set(parts):
            raise ValueError
        # Resolve every identity before sharing the first note. One call per distinct model.
        models = [self.presets.find(owners[key]) for key in parts]
        if action != "ensemble" and models[0].key == models[1].key:
            raise ValueError
        if action in ("lead", "backing"):
            model = models[0 if action == "lead" else 1]
            take = await timed(self.runner(model), request)
            keys = ("direction", "reply") if action == "lead" else ("harmony", "groove")
            return {"part": {key: take["plan"][key] for key in keys}, "take": take}
        rows = {}
        async with asyncio.timeout(GROUP_SECONDS):
            for model in dict.fromkeys(models):
                rows[model.key] = await timed(self.runner(model), request)
        result = {"takes": list(rows.values())}
        if action == "compare":
            return result
        plan = assign({k: row["plan"] for k, row in rows.items()}, owners)
        return {**result, "mix": dict(plan, palette=request["palette"]), "owners": owners}
