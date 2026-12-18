"""Share a Free Play mix or one saved Window Seat pair over local MCP standard I/O."""

import argparse
import asyncio
import json
import sqlite3
from contextlib import closing

from .briefs import BRIEFS
from .operator_log import add_diagnostic_option, diagnostic_logging
from .orchestrator import Coordinator
from .session import ROOT
from .session_store import ORIGINAL, read, require_current, session
from .suggestion import Request, matches
from .tools import Grants
from .window_seat import RULES, rhythm

URI = "score://window-seat/selection"
HISTORY = ROOT / "history.sqlite3"


def sounding(pair):
    """Report the actual glass attacks on the selected pair, counting from zero.

    >>> sounding(rhythm(9)), sounding(rhythm(89))
    ((1, 4, 7), (1, 4))
    """
    play = RULES[pair.branch]
    return tuple(i for i in pair.plucks if "pluck" in play(i, pair.guitar, pair.plucks))


def selection(request):
    """Read a fresh snapshot even when the editor starts a session after the client."""
    if HISTORY.exists():
        with closing(
            sqlite3.connect(HISTORY.resolve().as_uri() + "?mode=ro", uri=True, timeout=0)
        ) as db:
            db.row_factory = sqlite3.Row
            score = read(db, request.base)
            require_current(db, request.base)
    elif request.base == 0:
        score = ORIGINAL
    else:
        raise ValueError("Open the saved score first.")
    pair = score[request.bar // 2]
    return {
        "base": request.base,
        "bars": [request.bar, request.bar + 1],
        "mood": request.mood,
        "eighths_from_zero": sounding(pair),
    }


def server(request: Request, *, allow_preview=False):
    from mcp import MCPError, types
    from mcp.server import Server

    sources = matches(request)
    resource = types.Resource(
        name="Window Seat · selected glass", uri=URI, mimeType="application/json"
    )
    gate = asyncio.Lock()

    def tool(name, description, *, writes=False):
        fields = (
            {"source_bar": {"type": "integer", "enum": list(sources)}} if writes else {}
        )
        return types.Tool(
            name=name,
            description=description,
            annotations=types.ToolAnnotations(
                readOnlyHint=not writes, openWorldHint=False, destructiveHint=False
            ),
            inputSchema={
                "type": "object",
                "properties": fields,
                "additionalProperties": False,
                "required": list(fields),
            },
        )

    tools = [
        tool("read_selection", "Read the selected pair of bars and its glass rhythm."),
        tool(
            "find_phrase", "List source bars and zero-based eighths for the selected mood."
        ),
    ]
    if allow_preview:
        tools.append(
            tool(
                "preview_phrase",
                "Render one named glass preview for the editor. The accepted score stays in place.",
                writes=True,
            )
        )

    async def list_tools(ctx, params):
        return types.ListToolsResult(tools=tools)

    async def list_resources(ctx, params):
        return types.ListResourcesResult(resources=[resource])

    async def read_resource(ctx, params):
        if params.uri != URI:
            raise MCPError(-32002, "Choose the selected Window Seat passage.")
        try:
            body = selection(request)
        except (ValueError, sqlite3.Error, OSError) as error:
            raise MCPError(
                -32002, "Reopen the saved score at its current revision."
            ) from error
        return types.ReadResourceResult(
            contents=[
                types.TextResourceContents(
                    uri=URI, mimeType=resource.mime_type, text=json.dumps(body)
                )
            ]
        )

    def reply(data, *, failed=False):
        return types.CallToolResult(
            isError=failed,
            structuredContent=data,
            content=[types.TextContent(text=json.dumps(data))],
        )

    def refuse(code, message):
        return reply({"code": code, "message": message}, failed=True)

    async def preview(source):
        if gate.locked():
            return refuse("busy", "Wait for this take or cancel the preview.")
        async with gate:
            with session(HISTORY) as db:
                if (
                    db.execute(
                        "SELECT 1 FROM takes WHERE name = ?", (request.name,)
                    ).fetchone()
                    or (ROOT / f"preview-{request.name}.wav").exists()
                ):
                    return refuse(
                        "used", "Check session status or choose a fresh take name."
                    )
                grants = Grants(sources=frozenset(sources))
                async with Coordinator(
                    db,
                    grants=lambda: grants,
                    create_only=True,
                    propose_raw=lambda _: json.dumps({"source_bar": source}),
                ) as owner:
                    outcome = await owner.run(request)
                if outcome.status != "ready":
                    return refuse(outcome.status, outcome.reason)
                return reply(
                    {
                        "status": "preview",
                        "base": request.base,
                        "take": request.name,
                        "source_bar": source,
                        "bars": [request.bar, request.bar + 1],
                        "eighths_from_zero": sounding(
                            outcome.proposal.score[request.bar // 2]
                        ),
                        "file": outcome.path.as_posix(),
                    }
                )

    async def call_tool(ctx, params):
        args = params.arguments or {}
        try:
            current = selection(request)
            if params.name == "read_selection" and not args:
                return reply(current)
            if params.name == "find_phrase" and not args:
                return reply(
                    {
                        "phrases": [
                            {"source_bar": bar, "eighths_from_zero": rhythm(bar).plucks}
                            for bar in sources
                        ]
                    }
                )
            if (
                allow_preview
                and params.name == "preview_phrase"
                and args.keys() == {"source_bar"}
            ):
                source = args["source_bar"]
                if type(source) is int and source in sources:
                    return await preview(source)
            return refuse("scope", "Choose a listed tool and a source from this selection.")
        except ValueError:
            return refuse("stale", "Check session status and reopen the current revision.")
        except (OSError, sqlite3.Error):
            return refuse("storage", "Check the local rehearsal folder and session.")

    return Server(
        "code-to-score",
        version="1.0.0",
        on_list_tools=list_tools,
        on_call_tool=call_tool,
        on_list_resources=list_resources,
        on_read_resource=read_resource,
    )


def isolated_mix(query):
    """Keep external MCP I/O on the host. One fresh worker per permitted read."""
    from .inference.protocol import Unavailable
    from .mcp_mix import mix_server
    from .producer import mix_client
    from .sandbox import IsolationError

    remaining = 3
    busy = False

    async def dispatch(name, args):
        nonlocal remaining, busy
        if busy or remaining <= 0:
            raise ValueError("Finish the current read or open a new comparison.")
        busy = True
        remaining -= 1
        try:
            async with mix_client(query, isolated=True) as client:
                return await client.call(name, args)
        except (IsolationError, Unavailable, TimeoutError):
            raise ValueError("Check the isolated tools in runbooks/isolation.md.") from None
        finally:
            busy = False

    return mix_server(query, dispatch=dispatch)


async def serve(peer):
    from mcp import stdio_server

    async with stdio_server() as (reader, writer):
        await peer.run(reader, writer, peer.create_initialization_options())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mix", help="a Free Play music query for an in-memory comparison")
    parser.add_argument(
        "--isolated", action="store_true", help="require isolated --mix tools"
    )
    parser.add_argument("--bar", type=int, help="odd start bar of the selected pair")
    parser.add_argument("--base", type=int, help="accepted Window Seat revision")
    parser.add_argument("--mood", choices=BRIEFS)
    parser.add_argument("--take", help="allow one preview under this unused name")
    add_diagnostic_option(parser)
    args = parser.parse_args()
    try:
        if args.mix is not None:
            if any(v is not None for v in (args.bar, args.base, args.mood, args.take)):
                parser.error("Choose --mix on its own to compare Free Play arrangements.")
            from .mcp_mix import mix_server

            peer = isolated_mix(args.mix) if args.isolated else mix_server(args.mix)
        else:
            if args.isolated:
                parser.error("Use --isolated with --mix for read-only Free Play tools.")
            if None in (args.base, args.bar, args.mood):
                parser.error(
                    "Choose --mix or set --base, --bar and --mood for Window Seat."
                )
            request = Request(
                "reader" if args.take is None else args.take, args.base, args.bar, args.mood
            )
            peer = server(request, allow_preview=args.take is not None)
    except ValueError as error:
        parser.error(str(error))
    except ModuleNotFoundError as error:
        if error.name != "mcp":
            raise
        parser.error(
            "Use uv run --locked --extra mcp python -m score.mcp with your selection."
        )
    with diagnostic_logging(args.diagnostic_log):
        asyncio.run(serve(peer))


if __name__ == "__main__":
    main()
