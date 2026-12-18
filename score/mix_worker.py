"""Run up to three in-memory MCP calls on one projected Free Play mix."""

import asyncio
import json
import sys
from urllib.parse import urlencode

from .compose import distinct
from .mcp_mix import mix_server, parse_mix

# Inputs are flat settings or one call with up to four scalar arguments.
# Replies also include repeated links, chord passages and two bars of notes.
INPUT = 2048
OUTPUT = 65_536
CALLS = 3


def frame(data, *, reply=False):
    # Preserve the order of mix fields for the player's relative links.
    line = json.dumps(data, sort_keys=reply, separators=(",", ":"), allow_nan=False)
    raw = line.encode() + b"\n"
    if len(raw) > (OUTPUT if reply else INPUT):
        raise ValueError("Check the mix message size.")
    return raw


def arguments(name, args):
    """Take an owned copy before checking the tool-specific musical choices."""
    if (
        type(name) is not str
        or len(name) > 32
        or type(args) is not dict
        or len(args) > 4
        or any(
            type(k) is not str
            or len(k) > 32
            or type(v) not in (str, int, bool)
            or (type(v) is str and len(v) > 32)
            or (type(v) is int and not 0 <= v <= 127)
            for k, v in args.items()
        )
    ):
        raise ValueError("Choose a listed mix tool and check its inputs.")
    return args.copy()


def read(source):
    raw = source.readline(INPUT + 1)
    if not raw:
        return None
    # The fixed vocabulary has no arrays or braces in names or values.
    if len(raw) > INPUT or not raw.endswith(b"\n") or b"[" in raw or raw.count(b"{") > 2:
        raise ValueError
    data = json.loads(raw.decode("utf8"), object_pairs_hook=distinct)
    if type(data) is not dict:
        raise ValueError
    return data


async def serve(source, target):
    from mcp import Client

    mix = read(source)
    if not mix or any(type(value) is not str for value in mix.values()):
        raise ValueError
    query = urlencode(mix)
    if parse_mix(query) != mix:
        raise ValueError
    async with Client(mix_server(query)) as client:
        for serial in range(1, CALLS + 1):
            request = read(source)
            if request is None:
                return
            if (
                request.keys() != {"id", "name", "arguments"}
                or type(request["id"]) is not int
                or request["id"] != serial
            ):
                raise ValueError
            name = request["name"]
            response = await client.call_tool(name, arguments(name, request["arguments"]))
            if response.is_error:
                raise ValueError
            result = {"id": serial, "result": response.structured_content}
            target.write(frame(result, reply=True))
            target.flush()


if __name__ == "__main__":
    try:
        asyncio.run(serve(sys.stdin.buffer, sys.stdout.buffer))
    except (ExceptionGroup, ImportError, OSError, ValueError):
        # The host only accepts complete, exact results. Never echo a payload on error.
        raise SystemExit(1) from None
