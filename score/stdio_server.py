"""Standalone MCP worker. The host projects one selected pair and allowed excerpts."""

import json
import os
import sys

VERSION = "2026-07-28"
PREFIX = "io.modelcontextprotocol/"
LIMIT = 4096
RESOURCE = {
    "uri": "score://window-seat/9-10/plucks",
    "name": "Window Seat · plucks in bars 9 and 10",
    "mimeType": "application/json",
}
TOOL = {
    "name": "find_phrase",
    "description": "Find a sparse glass phrase in the selected Window Seat library.",
    "inputSchema": {
        "type": "object",
        "properties": {"bar": {"type": "integer", "enum": [89, 93]}},
        "required": ["bar"],
        "additionalProperties": False,
    },
    "annotations": {"readOnlyHint": True},
}
LISTS = {
    "server/discover": {
        "supportedVersions": [VERSION],
        "capabilities": {"resources": {}, "tools": {}},
        "_meta": {PREFIX + "serverInfo": {"name": "score-phrases", "version": "1.0.0"}},
    },
    "resources/list": {"resources": [RESOURCE]},
    "tools/list": {"tools": [TOOL]},
}


def error(code, message, **data):
    problem = {"code": code, "message": message}
    if data:
        problem["data"] = data
    return {"error": problem}


def complete(**data):
    return {"result": {"resultType": "complete", **data}}


def dispatch(method, params, view):
    if method == "initialize":
        return error(-32601, f"Use server/discover with MCP {VERSION}.")
    metadata = params.pop("_meta", None)
    if (
        type(metadata) is not dict
        or type(metadata.get(PREFIX + "clientCapabilities")) is not dict
        or type(metadata.get(PREFIX + "protocolVersion")) is not str
    ):
        return error(-32602, "Supply protocol metadata.")
    version = metadata[PREFIX + "protocolVersion"]
    if version != VERSION:
        return error(
            -32022, "Unsupported protocol version", requested=version, supported=[VERSION]
        )
    if method in LISTS and not params:
        return complete(**LISTS[method])
    if method == "resources/read" and params == {"uri": RESOURCE["uri"]}:
        return complete(
            contents=[
                {
                    "uri": RESOURCE["uri"],
                    "mimeType": RESOURCE["mimeType"],
                    "text": json.dumps(view["score"], sort_keys=True),
                }
            ]
        )
    if method == "tools/call" and set(params) == {"name", "arguments"}:
        args = params["arguments"]
        if (
            params["name"] == TOOL["name"]
            and type(args) is dict
            and set(args) == {"bar"}
            and type(args["bar"]) is int
            and args["bar"] in (89, 93)
        ):
            hit = view["phrases"].get(str(args["bar"]))
            return complete(
                content=[
                    {
                        "type": "text",
                        "text": json.dumps(hit, sort_keys=True) if hit else "Unavailable",
                    }
                ],
                isError=hit is None,
            )
    if method in (*LISTS, "resources/read", "tools/call"):
        return error(-32602, "Check the selection.")
    return error(-32601, "Unknown method.")


def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("Duplicate field.")
    return result


def serve():
    view = json.loads(os.environ.pop("SCORE_VIEW"))
    for _ in range(8):
        raw = sys.stdin.buffer.readline(LIMIT + 1)
        if len(raw) > LIMIT or not raw.endswith(b"\n"):
            return
        try:
            request = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
        except (ValueError, RecursionError):
            return
        if type(request) is not dict or request.get("jsonrpc") != "2.0":
            return
        # The host cancels the only in-flight call and closes the channel.
        if request.get("method") == "notifications/cancelled":
            return
        key = request.get("id")
        if type(key) not in (int, str):
            return
        if type(request.get("method")) is str and type(request.get("params")) is dict:
            reply = dispatch(request["method"], request["params"], view)
        else:
            reply = error(-32602, "Supply the method and parameters.")
        line = json.dumps({"jsonrpc": "2.0", "id": key, **reply}).encode() + b"\n"
        if len(line) > LIMIT:
            return
        sys.stdout.buffer.write(line)
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    serve()
