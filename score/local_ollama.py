"""Send one bounded chat to the musician's loopback Ollama service."""

import asyncio
import json
import os
from contextlib import contextmanager
from enum import StrEnum
from time import monotonic

import httpx
from langchain_ollama import ChatOllama
from langsmith import tracing_context

from .context import RESULT_BYTES

URL = "http://127.0.0.1:11434"
CONTEXT, OUTPUT = 2048, 96
MAX_WEIGHTS = 6 << 30
MAX_RESIDENT = 8 << 30
LIMITS = {"/api/tags": 262144, "/api/ps": 65536, "/api/show": 262144, "/api/chat": 8192}


class Problem(StrEnum):
    OFFLINE = "Start the local Ollama service or use the recorded preview."
    IDENTITY = "Check the installed local tag and its full approved digest."
    CAPACITY = "Check the model size, context window and resident models."
    REPLY = "Request one complete answer within the response budget."
    BUSY = "Finish or cancel a pending preview before requesting another."
    DEADLINE = "The local review window ended. Try the recorded preview."
    AUTH = "Start a local shell with OLLAMA_API_KEY unset."


class Unavailable(RuntimeError):
    def __init__(self, problem: Problem):
        self.problem = problem
        super().__init__(problem.value)


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise Unavailable(Problem.REPLY)
    return fields


def _local(row):
    return not (row.get("remote_host") or row.get("remote_model"))


class _Wire(httpx.AsyncBaseTransport):
    """Apply the byte limit before Ollama or LangChain can parse a response."""

    def __init__(self, model, transport, check, limits):
        self.context, self.output = limits
        self.check = check
        self.model = model
        self.transport = transport or httpx.AsyncHTTPTransport(trust_env=False, retries=0)
        self.measurements = {}
        self.content = None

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
        if path == "/api/chat" and self.check is not None:
            self.check()
        response = await self.transport.handle_async_request(request)
        try:
            if response.status_code != 200:
                raise Unavailable(Problem.OFFLINE)
            if response.headers.get("content-encoding", "identity") != "identity":
                raise Unavailable(Problem.REPLY)
            data = bytearray()
            async for block in response.aiter_raw():
                if len(data) + len(block) > LIMITS[path]:
                    raise Unavailable(Problem.REPLY)
                data.extend(block)
        finally:
            await response.aclose()
        body = json.loads(data.decode(), object_pairs_hook=_unique)
        if type(body) is not dict or "error" in body:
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
            or type(message.get("content")) is not str
            or len(message["content"].encode()) > RESULT_BYTES
        ):
            raise Unavailable(Problem.REPLY)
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
    if type(row["size"]) is not int or not 0 < row["size"] <= MAX_WEIGHTS:
        raise Unavailable(Problem.CAPACITY)
    resident = (await client.get("/api/ps")).json()["models"]
    if any(item.get("digest") != model.digest or not _local(item) for item in resident):
        raise Unavailable(Problem.CAPACITY)
    if (
        any(type(item["size"]) is not int or item["size"] <= 0 for item in resident)
        or sum(item["size"] for item in resident) > MAX_RESIDENT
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


@contextmanager
def _provider_errors():
    """Keep raw provider output out of the caller's error and preserve cancellation."""
    try:
        yield
    except Unavailable:
        raise
    except (TimeoutError, httpx.TimeoutException):
        raise Unavailable(Problem.DEADLINE) from None
    except (httpx.HTTPError, OSError):
        raise Unavailable(Problem.OFFLINE) from None
    except Exception:  # noqa: BLE001 — SDK errors may include prompts or responses
        raise Unavailable(Problem.REPLY) from None


class Lane:
    """Share a single inference slot and one waiting place on one event loop."""

    def __init__(self, model, *, transport=None):
        self.model = model
        self.transport = transport
        self._lock = asyncio.Lock()
        self._pending = 0

    async def run(
        self,
        prompt=None,
        schema=None,
        *,
        seconds=45,
        timing=None,
        check=None,
        limits=(CONTEXT, OUTPUT),
    ):
        context, output = limits
        if (
            type(context) is not int
            or type(output) is not int
            or not 0 < output <= OUTPUT
            or not output < context <= CONTEXT
        ):
            raise ValueError("Choose a context and reply within the local budget.")
        if os.environ.get("OLLAMA_API_KEY"):
            raise Unavailable(Problem.AUTH)
        if self._pending >= 2:
            raise Unavailable(Problem.BUSY)
        if not 0 < seconds <= 45:
            raise ValueError("Allow up to 45 seconds.")
        self._pending += 1
        start = monotonic()
        try:
            async with asyncio.timeout(seconds), self._lock:
                entered = monotonic()
                wire = _Wire(self.model, self.transport, check, (context, output))
                async with httpx.AsyncClient(
                    base_url=URL, transport=wire, trust_env=False
                ) as client:
                    with _provider_errors():
                        await _ready(client, self.model)
                    if prompt is None:
                        return self.model.digest
                    with _provider_errors(), tracing_context(enabled=False):
                        model = ChatOllama(
                            model=self.model.name,
                            base_url=URL,
                            cache=False,
                            temperature=0,
                            reasoning=False,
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
                        reply = await model.ainvoke(prompt, stream=False)
                        await _pin(client, self.model)
                    if wire.content is None or reply.content != wire.content:
                        raise Unavailable(Problem.REPLY)
                    if monotonic() - start >= seconds:
                        raise Unavailable(Problem.DEADLINE)
                    if timing is not None:
                        timing.update(queue=entered - start, **wire.measurements)
                    return reply
        except TimeoutError:
            raise Unavailable(Problem.DEADLINE) from None
        finally:
            self._pending -= 1
