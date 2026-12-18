"""Keep studio policy and schema checks on the host, Ollama in a fresh model job."""

import asyncio
from base64 import b64decode, b64encode
from contextlib import asynccontextmanager

import httpx

from ..isolation_policy import POLICIES
from ..local_ollama import ManagedLane, discover
from ..sandbox import CleanupRequired, IsolationError, WorkerBusy, job
from .model_worker import LIMITS, REQUEST_BYTES, permitted
from .models import PROFILES
from .protocol import Problem, Unavailable

POLICY = POLICIES["model"]
PROFILES_IN_JOB = {
    name: sizes for name, sizes in PROFILES.items() if sizes[1] * 1024 <= POLICY.memory
}


class _Transport(httpx.AsyncBaseTransport):
    def __init__(self, channel):
        self.channel = channel
        self.step = 0

    async def handle_async_request(self, request):
        self.step += 1
        if not permitted(self.step, request.method, str(request.url)) or any(
            name in request.headers
            for name in ("authorization", "proxy-authorization", "cookie")
        ):
            raise Unavailable(Problem.IDENTITY)
        if len(request.content) > REQUEST_BYTES:
            raise Unavailable(Problem.CAPACITY)

        # No suspension between _Wire's last grant check and writing the frame.
        serial = str(self.step).encode()
        try:
            await self.channel.send(serial + b" " + b64encode(request.content) + b"\n")
            line = await self.channel.read()
        except IsolationError:
            raise Unavailable(Problem.OFFLINE) from None
        try:
            if len(line) > POLICY.response or not line.endswith(b"\n"):
                raise ValueError
            received, code, encoded = line[:-1].split(b" ", 2)
            if received != serial or len(code) != 3 or not code.isdigit():
                raise ValueError
            status, data = int(code), b64decode(encoded, validate=True)
            if not 100 <= status <= 599 or len(data) > LIMITS[request.url.path]:
                raise ValueError
        except ValueError:
            raise Unavailable(Problem.REPLY) from None
        return httpx.Response(status, stream=httpx.ByteStream(data))


@asynccontextmanager
async def _connection():
    try:
        async with job("model") as channel:
            yield _Transport(channel)
    except CleanupRequired:
        raise Unavailable(Problem.CLEANUP) from None
    except WorkerBusy:
        raise Unavailable(Problem.BUSY) from None
    except IsolationError:
        raise Unavailable(Problem.OFFLINE) from None


def _check(provider, profile):
    if provider != "Ollama":
        raise Unavailable(Problem.IDENTITY)
    if profile not in PROFILES_IN_JOB:
        raise Unavailable(Problem.CAPACITY)


async def scan(provider, profile):
    _check(provider, profile)
    try:
        async with asyncio.timeout(5), _connection() as transport:
            return await discover(provider, profile, transport)
    except TimeoutError:
        raise Unavailable(Problem.DEADLINE) from None


class IsolatedLane(ManagedLane):
    def connection(self):
        if self.model is None:
            raise Unavailable(Problem.IDENTITY)
        _check(self.model.provider, self.model.profile)
        return _connection()
