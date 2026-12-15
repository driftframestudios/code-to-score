"""Discover local servers and ask for one bounded musical decision."""

import asyncio
import hashlib
import json
from dataclasses import dataclass
from typing import Protocol

from langchain_core.messages import AIMessage, convert_to_messages

from .models import RUNTIMES, Model
from .protocol import Problem, Refusal, Unavailable, local
from .replies import check_size, provider_object


@dataclass(frozen=True)
class Candidate:
    model: Model
    size: int | None
    context: int | None = None

    def capacity(self):
        if self.size is not None and not self.model.allows(self.size):
            raise Unavailable(Problem.CAPACITY)
        if self.context is not None and self.context < 2048:
            raise Unavailable(Problem.CAPACITY)


class Provider(Protocol):
    async def inventory(self, client, profile: str) -> list[Candidate]: ...

    async def exchange(
        self, model, prompt, schema, guard, limits, seconds, transport, timing, temperature
    ): ...


REQUEST_BYTES = 4096


def _wire(payload):
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()


async def read(client, path, payload=None):
    """Bound bytes before decoding. Never follow a runner to a different host."""
    limit = 262144 if payload is None else 8192
    body = b"" if payload is None else _wire(payload)
    if len(body) > REQUEST_BYTES:
        raise Unavailable(Problem.CAPACITY)
    async with client.stream(
        "GET" if payload is None else "POST",
        path,
        content=body,
        headers={"Accept-Encoding": "identity", "Content-Type": "application/json"},
    ) as response:
        if response.status_code in (408, 429, 500, 502, 503, 504):
            raise Unavailable(Problem.OFFLINE)
        if response.status_code in (401, 403):
            raise Unavailable(Problem.AUTH)
        if (
            response.status_code != 200
            or response.headers.get("content-encoding", "identity") != "identity"
        ):
            raise Unavailable(Problem.REPLY)
        raw = bytearray()
        async for chunk in response.aiter_raw():
            if len(raw) + len(chunk) > limit:
                raise Unavailable(Problem.REPLY)
            raw.extend(chunk)
    data = provider_object(raw)
    if "error" in data or not local(data):
        raise Unavailable(Problem.REPLY)
    return data


def candidates(rows, provider, profile):
    """A repeated ID cannot identify one model, even if only one entry looks local."""
    found = {}
    for row in rows:
        if type(row) is not dict:
            continue
        name = row.get({"Ollama": "name", "LM Studio": "key"}.get(provider, "id"))
        if type(name) is not str:
            continue
        # MLX LM can advertise its startup checkpoint by absolute path. Use the
        # documented startup alias and keep the path out of the picker and presets.
        path_id = None
        if provider == "MLX" and name.startswith("/"):
            path_id = hashlib.sha256(name.encode()).hexdigest()
            name = "default_model"
        if name in found or not local(row):
            found[name] = None
            continue
        found[name] = None
        size = context = None
        if provider == "Ollama":
            size = row.get("size", 0)
            digest = row.get("digest")
            if row.get("model", name) != name or size is None:
                continue
        else:
            # A catalog fingerprint detects metadata changes. It cannot attest weights.
            if provider == "LM Studio":
                if row.get("type") != "llm":
                    continue
                size = row.get("size_bytes")
                context = row.get("max_context_length")
            else:
                meta = row.get("meta")
                size = meta.get("size") if isinstance(meta, dict) else None
                context = row.get("max_model_len")
            identity = [
                provider,
                name,
                size,
                context,
                path_id,
                row.get("architecture"),
                row.get("quantization"),
                row.get("owned_by"),
                row.get("root"),
                row.get("parent"),
                row.get("revision"),
                row.get("digest"),
            ]
            digest = hashlib.sha256(
                json.dumps(identity, sort_keys=True).encode()
            ).hexdigest()
        if any(v is not None and (type(v) is not int or v <= 0) for v in (size, context)):
            continue
        try:
            found[name] = Candidate(Model(name, digest, provider, profile), size, context)
        except ValueError:
            continue
    return [item for item in found.values() if item is not None]


def chat(prompt, schema, model, output, temperature=0):
    roles = {"human": "user", "system": "system"}
    messages = [
        {"role": roles[m.type], "content": m.content} for m in convert_to_messages(prompt)
    ]
    # MLX reads the schema in the prompt. Other runners also take it as a
    # parameter. Include the text fallback only when it fits the same budget.
    messages[-1]["content"] += "\nReturn only a JSON object matching the schema."
    request = {
        "model": model.name,
        "messages": messages,
        "max_tokens": output,
        "stream": False,
        "temperature": temperature,
    }
    if model.provider == "MLX":
        request["chat_template_kwargs"] = {"enable_thinking": False}
    else:
        request["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "score", "strict": True, "schema": schema},
        }
    original = messages[-1]["content"]
    messages[-1]["content"] += "\n" + json.dumps(schema, separators=(",", ":"))
    if model.provider != "MLX" and len(_wire(request)) > REQUEST_BYTES:
        messages[-1]["content"] = original
    return request


def answer(data, model, limits):
    context, output = limits
    if data.get("model") != model.name:
        raise Unavailable(Problem.IDENTITY)
    (choice,) = data["choices"]
    msg = choice["message"]
    if (
        choice["finish_reason"] != "stop"
        or msg["role"] != "assistant"
        or msg.get("tool_calls")
        or msg.get("refusal")
    ):
        raise Unavailable(Refusal.INCOMPLETE)
    check_size(msg.get("content"))
    usage = data["usage"]
    p, n = usage["prompt_tokens"], usage["completion_tokens"]
    if (
        type(p) is not int
        or type(n) is not int
        or not 0 < p <= context - output
        or not 0 < n <= output
    ):
        raise Unavailable(Problem.CAPACITY)
    return AIMessage(
        content=msg["content"],
        response_metadata={"done_reason": "stop"},
        usage_metadata={"input_tokens": p, "output_tokens": n, "total_tokens": p + n},
    )


@dataclass(frozen=True)
class Compatible:
    provider: str

    async def inventory(self, client, profile):
        endpoint, key = (
            ("/api/v1/models", "models")
            if self.provider == "LM Studio"
            else ("/v1/models", "data")
        )
        return candidates((await read(client, endpoint))[key], self.provider, profile)

    async def verify(self, client, model):
        for item in await self.inventory(client, model.profile):
            if item.model == model:
                item.capacity()
                return
        raise Unavailable(Problem.IDENTITY)

    async def exchange(
        self, model, prompt, schema, guard, limits, seconds, transport, timing, temperature
    ):
        async with client_for(self.provider, transport, seconds) as client:
            await self.verify(client, model)
            if prompt is None:
                return model.digest
            body = chat(prompt, schema, model, limits[1], temperature)
            # A grant or pending task may have been withdrawn as the catalog arrived.
            await asyncio.sleep(0)
            guard()
            result = answer(await read(client, "/v1/chat/completions", body), model, limits)
            await self.verify(client, model)
            return result


def client_for(provider, transport=None, seconds=4):
    import httpx

    return httpx.AsyncClient(
        base_url=f"http://127.0.0.1:{RUNTIMES[provider]}",
        transport=transport,
        timeout=seconds,
        trust_env=False,
        follow_redirects=False,
    )
