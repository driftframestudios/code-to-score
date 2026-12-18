"""Coordinate bounded local inference and adapt Ollama’s native chat API."""

import asyncio
import os
from contextlib import asynccontextmanager, contextmanager, nullcontext
from math import ceil
from time import monotonic

import httpx
from langchain_ollama import ChatOllama
from langsmith import tracing_context

from .inference.model_worker import LIMITS
from .inference.models import RUNTIMES
from .inference.protocol import Problem, Refusal, ReplyError, Unavailable
from .inference.protocol import local as _local
from .inference.providers import Compatible, Provider, candidates, client_for, read
from .inference.replies import RESULT_BYTES, check_size, provider_object, read_choices

URL = "http://127.0.0.1:11434"
CONTEXT, OUTPUT = 2048, 96


class _Wire(httpx.AsyncBaseTransport):
    """Apply the byte limit before Ollama or LangChain can parse a response."""

    def __init__(self, model, transport, check, limits):
        self.context, self.output = limits
        self.check = check
        self.model = model
        self.transport = transport or httpx.AsyncHTTPTransport(trust_env=False, retries=0)
        self.measurements = {}
        self.content = None
        self.sent = False

    async def aclose(self):
        await self.transport.aclose()

    async def handle_async_request(self, request):
        path = request.url.path
        if (
            path not in LIMITS
            or str(request.url) != URL + path
            or "authorization" in request.headers
        ):
            raise Unavailable(Problem.IDENTITY)
        if path == "/api/chat" and len(request.content) > 4096:
            raise Unavailable(Problem.CAPACITY)
        request.headers["accept-encoding"] = "identity"
        # ChatOllama yields during prompt preparation. Recheck at dispatch.
        if path == "/api/chat":
            if self.check is not None:
                self.check()
            # One wire belongs to one exchange. Spend its only generation
            # before yielding, including when the response is lost.
            if self.sent:
                raise Unavailable(Problem.EXHAUSTED)
            self.sent = True
        response = await self.transport.handle_async_request(request)
        try:
            if response.status_code in (408, 429, 500, 502, 503, 504):
                raise Unavailable(Problem.OFFLINE)
            if response.status_code in (401, 403):
                raise Unavailable(Problem.STALE)
            if response.status_code != 200:
                raise Unavailable(Problem.REPLY)
            if response.headers.get("content-encoding", "identity") != "identity":
                raise Unavailable(Problem.REPLY)
            data = bytearray()
            async for block in response.aiter_raw():
                if len(data) + len(block) > LIMITS[path]:
                    raise Unavailable(Problem.REPLY)
                data.extend(block)
        finally:
            await response.aclose()
        body = provider_object(data)
        if "error" in body:
            raise Unavailable(Problem.REPLY)
        if not _local(body):
            raise Unavailable(Problem.IDENTITY)
        if path == "/api/chat":
            self._accept(body)
        return httpx.Response(200, content=bytes(data), request=request)

    def _accept(self, body):
        message = body["message"]
        if body.get("model") != self.model.name:
            raise Unavailable(Problem.IDENTITY)
        if (
            body.get("done") is not True
            or body.get("done_reason") != "stop"
            or message.get("role") != "assistant"
            or message.get("tool_calls")
        ):
            raise Unavailable(Refusal.INCOMPLETE)
        check_size(message.get("content"))
        prompt, output = body["prompt_eval_count"], body["eval_count"]
        if (
            type(prompt) is not int
            or not 0 < prompt <= self.context - self.output
            or type(output) is not int
            or not 0 < output <= self.output
        ):
            raise Unavailable(Problem.CAPACITY)
        self.content = message["content"]
        for key, field in (
            ("load", "load_duration"),
            ("prefill", "prompt_eval_duration"),
            ("generation", "eval_duration"),
        ):
            ns = body.get(field)
            if type(ns) is int and ns >= 0:
                self.measurements[key] = ns / 1e9


async def _pin(client, model):
    entries = (await client.get("/api/tags")).json()["models"]
    matches = [entry for entry in entries if entry["name"] == model.name]
    if len(matches) != 1:
        raise Unavailable(Problem.IDENTITY)
    row = matches[0]
    if (
        row["digest"] != model.digest
        or not _local(row)
        or row.get("model", model.name) != model.name
    ):
        raise Unavailable(Problem.IDENTITY)
    if not model.allows(row["size"]):
        raise Unavailable(Problem.CAPACITY)
    resident = (await client.get("/api/ps")).json()["models"]
    if any(
        model.name in (row.get("name"), row.get("model"))
        and row.get("digest") != model.digest
        for row in resident
    ):
        raise Unavailable(Problem.IDENTITY)
    if any(not _local(item) for item in resident):
        raise Unavailable(Problem.CAPACITY)
    if any(type(item["size"]) is not int or item["size"] <= 0 for item in resident) or (
        resident and not model.allows(sum(item["size"] for item in resident), resident=True)
    ):
        raise Unavailable(Problem.CAPACITY)


async def _ready(client, model):
    await _pin(client, model)
    info = (await client.post("/api/show", json={"model": model.name})).json()
    details = info["model_info"]
    length = details[details["general.architecture"] + ".context_length"]
    if (
        type(info["capabilities"]) is not list
        or type(length) is not int
        or length < CONTEXT
        or "completion" not in info["capabilities"]
    ):
        raise Unavailable(Problem.CAPACITY)

    return "thinking" in info["capabilities"]


@contextmanager
def _provider_errors():
    """Keep raw provider output out of the caller's error and preserve cancellation."""
    try:
        yield
    except Unavailable:
        raise
    except ReplyError as failure:
        raise Unavailable(failure.refusal) from None
    except (TimeoutError, httpx.TimeoutException):
        raise Unavailable(Problem.DEADLINE) from None
    except (httpx.HTTPError, OSError):
        raise Unavailable(Problem.OFFLINE) from None
    except Exception:  # noqa: BLE001 — SDK errors may include prompts or responses
        raise Unavailable(Problem.REPLY) from None


def _choice(content, schema, limit):
    """The studio asks for one flat JSON object of approved integer or string choices."""
    if schema is None:
        raise Unavailable(Problem.REPLY)
    read_choices(content, schema, limit=limit)


def _authorize(check):
    if os.environ.get("OLLAMA_API_KEY"):
        raise Unavailable(Problem.AUTH)
    if check is not None:
        try:
            if check() is not False:
                return
        except Exception:  # noqa: BLE001 — access checks can include private project data
            raise Unavailable(Problem.STALE) from None
        raise Unavailable(Problem.STALE)


class Ollama:
    async def inventory(self, client, profile):
        rows = (await read(client, "/api/tags"))["models"]
        return candidates(rows, "Ollama", profile)

    async def exchange(
        self, model, prompt, schema, guard, limits, seconds, transport, timing, temperature
    ):
        context, output = limits
        wire = _Wire(model, transport, guard, limits)
        async with httpx.AsyncClient(
            base_url=URL, transport=wire, trust_env=False
        ) as client:
            with _provider_errors():
                thinking = await _ready(client, model)
            if prompt is None:
                guard()
                return model.digest
            with _provider_errors(), tracing_context(enabled=False):
                chat = ChatOllama(
                    model=model.name,
                    base_url=URL,
                    cache=False,
                    temperature=temperature,
                    reasoning=False if thinking else None,
                    num_ctx=context,
                    num_predict=output,
                    format=schema,
                    client_kwargs={
                        "trust_env": False,
                        "follow_redirects": False,
                        "timeout": seconds,
                    },
                    async_client_kwargs={"transport": wire},
                )
                reply = await chat.ainvoke(prompt, stream=False)
                await _pin(client, model)
            if wire.content is None or reply.content != wire.content:
                raise Unavailable(Problem.REPLY)
        timing.update(wire.measurements)
        return reply


PROVIDERS: dict[str, Provider] = {
    name: Ollama() if name == "Ollama" else Compatible(name) for name in RUNTIMES
}


async def discover(provider, profile, transport=None):
    if provider not in PROVIDERS:
        raise ValueError("Choose an available local runner.")
    _authorize(None)
    with _provider_errors():
        async with asyncio.timeout(5), client_for(provider, transport) as client:
            return await PROVIDERS[provider].inventory(client, profile)


class Lane:
    """Share a single inference slot and one waiting place on one event loop."""

    # Single-run tools such as answer.py validate their richer schema after delivery.
    _validator = None

    def __init__(self, model, *, transport=None):
        self.model = model
        self.transport = transport
        self._lock = asyncio.Lock()
        self._pending = 0
        self._clock = monotonic

    def connection(self):
        return nullcontext(self.transport)

    @asynccontextmanager
    async def _slot(self, seconds, inference):
        _authorize(None)
        if self._pending >= 2:
            raise Unavailable(Problem.BUSY)
        self._pending += 1
        start = self._clock()
        try:
            async with asyncio.timeout(seconds) as timer, self._lock:
                if self._clock() - start >= seconds:
                    raise Unavailable(Problem.DEADLINE)
                yield start
                if timer.expired() or self._clock() - start >= seconds:
                    raise Unavailable(Problem.DEADLINE)
                if asyncio.current_task().cancelling():
                    raise asyncio.CancelledError
        except TimeoutError:
            raise Unavailable(Problem.DEADLINE) from None
        finally:
            self._pending -= 1

    async def run(
        self,
        prompt=None,
        schema=None,
        *,
        seconds=45,
        timing=None,
        check=None,
        limits=(CONTEXT, OUTPUT),
        reply_bytes=RESULT_BYTES,
        temperature=0,
    ):
        context, output = limits
        if (
            type(context) is not int
            or type(output) is not int
            or type(reply_bytes) is not int
            or not 0 < reply_bytes <= RESULT_BYTES
            or not 0 < output <= OUTPUT
            or not output < context <= CONTEXT
        ):
            raise ValueError("Choose a context and reply within the local budget.")
        if type(temperature) not in (float, int) or not 0 <= temperature <= 1:
            raise ValueError("Choose a sampling temperature from 0 to 1.")
        if not 0 < seconds <= 45:
            raise ValueError("Allow up to 45 seconds.")
        async with self._slot(seconds, prompt is not None) as start:
            entered = self._clock()

            def guard():
                if asyncio.current_task().cancelling():
                    raise asyncio.CancelledError
                _authorize(check)
                if self._clock() - start >= seconds:
                    raise Unavailable(Problem.DEADLINE)

            guard()
            measured = {}
            async with self.connection() as transport:
                guard()
                with _provider_errors():
                    reply = await PROVIDERS[self.model.provider].exchange(
                        self.model,
                        prompt,
                        schema,
                        guard,
                        limits,
                        seconds,
                        transport,
                        measured,
                        temperature,
                    )
                    if prompt is not None and self._validator:
                        self._validator(reply.content, schema, reply_bytes)
            guard()
            if timing is not None:
                timing.update(queue=entered - start, **measured)
            return reply


def _availability(retry_at, now, probing):
    """The first request at the boundary can test recovery. A second has to wait.

    >>> [_availability(22, t, busy) for t, busy in [(21.9, False), (22, False), (22, True)]]
    ['waiting', 'probe due', 'probing']
    """
    if retry_at is None:
        return "available"
    if probing:
        return "probing"
    return "waiting" if now < retry_at else "probe due"


class ManagedLane(Lane):
    """One loopback runner per studio process. Only the active turn owns recovery."""

    _validator = staticmethod(_choice)

    def __init__(self, model, *, transport=None, clock=monotonic):
        super().__init__(model, transport=transport)
        self._clock = clock
        self._retry_at = None
        self._probing = False
        self._epoch = self._streak = 0
        self._counts = {
            "attempts": 0,
            "succeeded": 0,
            "failed": 0,
            "rejected": 0,
            "cancelled": 0,
            "denied": 0,
            "malformed": 0,
        }
        self._outcome = "untried"
        self._reason = None
        self._last_ms = None

    def stats(self):
        """Return bounded process counters. Availability describes admission only."""
        now = self._clock()
        state = _availability(self._retry_at, now, self._probing)
        circuit = {"available": "closed", "waiting": "open"}.get(state, "half-open")
        delay = 0 if self._retry_at is None else max(0, self._retry_at - now)
        return dict(
            self._counts,
            circuit=circuit,
            availability="busy" if self._pending >= 2 and state == "available" else state,
            pending=self._pending,
            last_ms=self._last_ms,
            last_outcome=self._outcome,
            last_reason=self._reason,
            retry_after_ms=ceil(1000 * delay),
        )

    def _admit(self, epoch, inference):
        state = _availability(self._retry_at, self._clock(), self._probing)
        if state == "probing":
            raise Unavailable(Problem.BUSY)
        if (
            epoch != self._epoch
            or state == "waiting"
            or (state == "probe due" and not inference)
        ):
            raise Unavailable(Problem.COOLING)

    @asynccontextmanager
    async def _slot(self, seconds, inference):
        epoch = self._epoch
        entered = None
        try:
            self._admit(epoch, inference)
            async with super()._slot(seconds, inference) as start:
                # An earlier failure may have opened the circuit while we waited.
                self._admit(epoch, inference)
                entered = self._clock()
                self._probing = self._retry_at is not None
                self._counts["attempts"] += 1
                yield start
        except asyncio.CancelledError:
            self._counts["cancelled"] += 1
            if entered is not None:
                self._outcome = "cancelled"
                self._reason = None
            raise
        except Unavailable as error:
            problem = error.problem
            self._counts["rejected" if entered is None else "failed"] += 1
            if problem in (Problem.AUTH, Problem.STALE, Problem.IDENTITY, Problem.CAPACITY):
                self._counts["denied"] += 1
            if problem == Problem.REPLY:
                self._counts["malformed"] += 1
            if entered is not None:
                self._outcome = problem.name.lower()
                self._reason = error.reason
                if problem in (Problem.OFFLINE, Problem.DEADLINE):
                    self._streak += 1
                    if self._streak >= 2:
                        self._epoch += 1
                        self._retry_at = self._clock() + 10
            raise
        else:
            self._counts["succeeded"] += 1
            self._outcome = "answered" if inference else "ready"
            self._reason = None
            if inference:
                self._streak = 0
                self._retry_at = None
        finally:
            if entered is not None:
                self._last_ms = round((self._clock() - entered) * 1000)
                self._probing = False
