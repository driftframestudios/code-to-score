"""Compare direct reads with a local, read-only MCP client."""

import argparse
import asyncio
import json
import sys
from contextlib import asynccontextmanager, suppress
from hashlib import sha256
from pathlib import Path
from time import monotonic

from . import sandbox
from .context import Selection, written_sources
from .export import publish, wav
from .launcher import child_environment, private_directory
from .library import Library, audition, examples
from .operator_log import add_diagnostic_option, diagnostic_logging
from .session_store import require_current, session
from .suggestion import Request
from .tools import Grants, Tools

SERVER = "798133c640880547742f7bcac4714b52dc364edb313c8977dbade24d1a603db3"
CONTRACT = "4df4338cfcfb4c6f858a7079fc7bff8ad752759212663ea13bfd65b64aaf57fc"
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
    "io.modelcontextprotocol/clientInfo": {"name": "score-listener", "version": "1.0.0"},
}
URI = "score://window-seat/9-10/plucks"
LIMIT = 4096
REQUEST = Request("listener", 0, 9, "sparse")
READS = Grants(
    operations=frozenset(("read_selection", "find_phrase")), sources=frozenset((89, 93))
)


class ReviewRequired(ValueError):
    """The host can keep reading directly while the operator reviews the peer."""


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def distinct(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ReviewRequired("Review the repeated fields.")
    return fields


def record(phrase):
    return {
        "id": phrase.id,
        "digest": phrase.digest,
        "slots": list(phrase.slots),
        "notes": list(phrase.notes),
    }


def permitted(library, project, bars):
    """Only the written revision of a granted phrase can enter the view.

    >>> with Library() as library:
    ...     library.rebuild(examples())
    ...     library.revoke("window-seat", "window-89")
    ...     [p.slots for p in permitted(library, "window-seat", (89, 93))]
    [(3,)]
    """
    for bar in bars:
        key = f"window-{bar}"
        phrase = library.read(project, key, written_sources()[key])
        if phrase is not None:
            yield phrase


class View:
    """Bind the read-only resource and lookup to the same project and grants."""

    def __init__(self, room):
        self.room = room
        self.db, self.library = room.db, room.library
        self.project = room.project
        self.version = room.library.version
        self.access = room.grants()

    def check(self):
        require_current(self.room.db, REQUEST.base)
        if (
            self.room.project != self.project
            or self.room.db is not self.db
            or self.room.library is not self.library
            or self.room.library.version != self.version
            or self.room.grants() != self.access
        ):
            raise PermissionError("Choose a fresh selection after the access change.")

    async def project_data(self):
        self.check()
        tools = Tools(
            self.room.db, REQUEST, deadline=monotonic() + 4, grants=self.room.grants
        )
        slots = await tools.call("read_selection")
        bars = await tools.call("find_phrase")
        self.check()
        phrases = permitted(self.room.library, self.project, bars)
        return {
            "score": {"revision": REQUEST.base, "bars": [9, 10], "plucks": list(slots)},
            "phrases": {str(p.bar): record(p) for p in phrases},
        }


async def close(child):
    """Reap the worker before returning a deadline or caller cancellation."""
    child.stdin.close()
    cleanup = asyncio.create_task(_reap(child))
    cancelled = None
    while not cleanup.done():
        try:
            await asyncio.shield(cleanup)
        except asyncio.CancelledError as error:
            cancelled = error
    cleanup.result()
    if cancelled is not None:
        raise cancelled


async def _reap(child):
    try:
        await asyncio.wait_for(child.wait(), 0.25)
    except TimeoutError:
        with suppress(ProcessLookupError):
            child.kill()
        await child.communicate()


class Client:
    def __init__(self, child, view, data, *, channel=None):
        self.child = child
        self.channel = channel
        self.view = view
        self.data = data
        self.serial = 0
        self.busy = False
        self.closed = False

    async def _call(self, method, **params):
        if self.busy or self.closed:
            raise ReviewRequired("Use one request at a time on an open listener.")
        self.busy = True
        try:
            return await self._exchange(method, params)
        finally:
            self.busy = False

    async def _exchange(self, method, params):
        self.serial += 1
        key = self.serial
        message = {
            "jsonrpc": "2.0",
            "id": key,
            "method": method,
            "params": {"_meta": META, **params},
        }
        line = encode(message) + b"\n"
        if key > 8 or len(line) > LIMIT:
            raise ReviewRequired("Open a fresh listener for this request.")
        self.view.check()
        try:
            async with asyncio.timeout(2):
                if self.channel is None:
                    self.child.stdin.write(line)
                    await self.child.stdin.drain()
                    line = await self.child.stdout.readline()
                else:
                    await self.channel.send(line)
                    line = await self.channel.read()
                    await asyncio.sleep(0)  # Apply any withdrawal queued with the reply.
        except (asyncio.CancelledError, TimeoutError):
            self.closed = True
            if self.channel is not None:
                # The broker tears down the entire job on context exit.
                raise
            notice = {
                "jsonrpc": "2.0",
                "method": "notifications/cancelled",
                "params": {"requestId": key},
            }
            with suppress(OSError):
                self.child.stdin.write(encode(notice) + b"\n")
            await close(self.child)
            raise
        self.view.check()
        if self.closed:
            raise ReviewRequired("Open a fresh listener for this request.")
        # The largest pinned shape is tools/list. Count even delimiters in
        # strings to bound nesting before a recursive decode.
        if (
            len(line) > LIMIT
            or not line.endswith(b"\n")
            or line.count(b"{") + line.count(b"[") > 32
        ):
            raise ReviewRequired("Check the score server connection.")
        try:
            reply = json.loads(line.decode(), object_pairs_hook=distinct)
        except ValueError:
            raise ReviewRequired("Check the score server reply.") from None
        if (
            type(reply) is not dict
            or set(reply) != {"id", "jsonrpc", "result"}
            or reply["jsonrpc"] != "2.0"
            or type(reply["id"]) is not int
            or reply["id"] != key
            or type(reply["result"]) is not dict
        ):
            raise ReviewRequired("Use the reviewed server with MCP 2026-07-28.")
        result = reply["result"]
        if result.setdefault("resultType", "complete") != "complete":
            raise ReviewRequired("Use a complete result for this read.")
        return result

    async def discover(self):
        server = await self._call("server/discover")
        if server.get("supportedVersions") != ["2026-07-28"] or server.get(
            "capabilities"
        ) != {"resources": {}, "tools": {}}:
            raise ReviewRequired("Choose the read-only MCP 2026-07-28 server.")
        contract = {
            "server/discover": server,
            "resources/list": await self._call("resources/list"),
            "tools/list": await self._call("tools/list"),
        }
        try:
            digest = sha256(encode(contract)).hexdigest()
        except ValueError:
            raise ReviewRequired("Check the score server reply.") from None
        if digest != CONTRACT:
            raise ReviewRequired(
                "Review the server capabilities, descriptions and schemas."
            )

    async def score(self):
        result = await self._call("resources/read", uri=URI)
        contents = [
            {
                "uri": URI,
                "mimeType": "application/json",
                "text": encode(self.data["score"]).decode(),
            }
        ]
        if result != {"resultType": "complete", "contents": contents}:
            raise ReviewRequired("Check the returned selection.")
        return json.loads(result["contents"][0]["text"])

    async def phrase(self, bar):
        if type(bar) is not int or bar not in (89, 93):
            raise ValueError("Choose bar 89 or 93.")
        result = await self._call("tools/call", name="find_phrase", arguments={"bar": bar})
        expected = self.data["phrases"].get(str(bar))
        content = [
            {
                "type": "text",
                "text": encode(expected).decode() if expected else "Unavailable",
            }
        ]
        if result.get("isError") is not (expected is None) or result != {
            "resultType": "complete",
            "isError": expected is None,
            "content": content,
        }:
            raise ReviewRequired("Check the phrase against the selected score.")
        if expected is None:
            return None
        item = json.loads(result["content"][0]["text"])
        return self.view.room.library.read(self.view.project, item["id"], item["digest"])


@asynccontextmanager
async def _native(view, data, script):
    with private_directory("cts-reader-") as folder:
        env = dict(child_environment(folder), SCORE_VIEW=encode(data).decode())
        worker = Path(folder) / "worker.py"
        worker.write_bytes(script)
        view.check()
        child = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-S",
            "-B",
            str(worker),
            cwd=folder,
            env=env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            limit=LIMIT,
        )
        try:
            yield child
        finally:
            await close(child)


@asynccontextmanager
async def listener(room, *, isolated=False):
    """One opt-in process with a fixed lifetime and a single read-only projection."""
    view = View(room)
    data = await view.project_data()
    script = (
        Path(__file__).with_name("stdio_server.py").read_bytes().replace(b"\r\n", b"\n")
    )
    if sha256(script).hexdigest() != SERVER:
        raise ReviewRequired("Review the changed score server before launching it.")
    worker = sandbox.job("phrase") if isolated else _native(view, data, script)
    async with asyncio.timeout(8), worker as transport:
        if isolated:
            await asyncio.sleep(0)
            view.check()  # Admission can wait while the owner changes grants.
            await transport.send(encode(data) + b"\n")
            client = Client(None, view, data, channel=transport)
        else:
            client = Client(transport, view, data)
        try:
            await client.discover()
            yield client
        finally:
            client.closed = True


async def compare(room, bar, *, isolated=False):
    direct = await View(room).project_data()
    item = direct["phrases"].get(str(bar))
    if item is None:
        raise PermissionError("Choose an allowed phrase.")
    baseline = room.library.read(room.project, item["id"], item["digest"])
    async with listener(room, isolated=isolated) as client:
        score = await client.score()
        phrase = await client.phrase(bar)
    client.view.check()
    if phrase is None or score != direct["score"] or phrase != baseline:
        raise ReviewRequired("Check the source and selection.")
    origin, samples = audition(phrase)
    start, expected = audition(baseline)
    audio = wav(samples)
    if start != origin or audio != wav(expected):
        raise ReviewRequired("Compare the phrase timing and sound.")
    return score, phrase, audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bar", nargs="?", type=int, choices=(89, 93), default=89)
    parser.add_argument(
        "--isolated", action="store_true", help="Require an isolated phrase reader."
    )
    parser.add_argument(
        "--wav", action="store_true", help="Save the source phrase with neighboring notes."
    )
    add_diagnostic_option(parser)
    args = parser.parse_args()
    try:
        with (
            diagnostic_logging(args.diagnostic_log),
            Library() as library,
            session(Path(":memory:")) as db,
        ):
            library.rebuild(examples())
            room = Selection(db, library, grants=lambda: READS)
            score, phrase, audio = asyncio.run(
                compare(room, args.bar, isolated=args.isolated)
            )
        print("Phrase reader ·", "isolated" if args.isolated else "native")
        print("Window Seat · bars 9–10 · plucks", score["plucks"])
        print(
            "Direct and MCP agree ·",
            phrase.id,
            "· eighths",
            phrase.slots,
            "· MIDI",
            phrase.notes,
        )
        if args.wav:
            path = Path("rehearsals") / f"listener-{phrase.id}.wav"
            publish(path, audio)
            print(path)
    except sandbox.IsolationError as error:
        parser.exit(1, f"{error}\n")
    except (OSError, ValueError, RecursionError) as error:
        reason = (
            str(error) if isinstance(error, ReviewRequired) else "Check the local listener."
        )
        parser.exit(
            1, reason + f" Try python -m score.search window-{args.bar} --mode id.\n"
        )


if __name__ == "__main__":
    main()
