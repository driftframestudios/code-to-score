"""Broker a fixed local job. Only this trusted host process contacts Docker."""

import argparse
import asyncio
import json
import os
import re
import secrets
import subprocess
from contextlib import asynccontextmanager, contextmanager, suppress
from pathlib import Path
from threading import BoundedSemaphore, Event
from time import monotonic, time

from .isolation_policy import LABEL, LEASE, MIB, POLICIES, image_id, version
from .launcher import _windows_folder, child_environment, private_directory
from .operator_log import WORKER_LOG as LOG
from .operator_log import add_diagnostic_option, diagnostic_logging

_CAPACITY = {"model": BoundedSemaphore(1), "tools": BoundedSemaphore(2)}
_UNCERTAIN = Event()
_ID = re.compile("[a-f0-9]{64}")
SCRATCH = "rw,nosuid,nodev,noexec,size=64m,mode=1777"
PYTHON = "/usr/local/bin/python3.12"


class IsolationError(ValueError):
    def __init__(self, message="Check the isolated worker setup in runbooks/isolation.md."):
        super().__init__(message)


class CleanupRequired(IsolationError):
    """The operator must confirm removal and restart the broker."""


class WorkerBusy(IsolationError):
    """An existing request is using the last slot."""


def _endpoint():
    value = os.environ.get("CTS_DOCKER_HOST", "")
    if os.name == "nt":
        if value in {
            "npipe:////./pipe/docker_engine",
            "npipe:////./pipe/dockerDesktopLinuxEngine",
        }:
            return value
    elif value.startswith("unix:///"):
        target = Path(value[7:]).resolve(strict=True)
        if target.is_socket():
            return f"unix://{target}"
    raise IsolationError("Choose a local Linux engine in runbooks/isolation.md.")


def _docker():
    if os.name == "nt":
        paths = [_windows_folder(0x26) / "Docker/Docker/resources/bin/docker.exe"]
    else:
        paths = [
            Path(path)
            for path in (
                "/usr/bin/docker",
                "/usr/local/bin/docker",
                "/opt/homebrew/bin/docker",
                "/Applications/Docker.app/Contents/Resources/bin/docker",
            )
        ]
    for path in paths:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path.resolve(strict=True))
    raise IsolationError()


def _flags(name, kind):
    p = POLICIES[kind]
    return [
        "create",
        "-i",
        "--name",
        name,
        "--label",
        f"{LEASE}={int(time()) + p.seconds + 20}",
        "--pull=never",
        "--network=none",
        "--ipc=none",
        "--cgroupns=private",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges=true",
        "--user=65534:65534",
        "--read-only",
        "--log-driver=none",
        "--no-healthcheck",
        "--workdir=/tmp",
        "--tmpfs",
        f"/tmp:{SCRATCH}",
        "--ulimit",
        "nofile=64:64",
        f"--cpus={p.cpus}",
        f"--pids-limit={p.pids}",
        f"--memory={p.memory}m",
        f"--memory-swap={p.memory}m",
        "--entrypoint",
        PYTHON,
    ]


def _verify(record, image, kind, name):
    """Inspect effective create options before starting even a reviewed image."""
    p = POLICIES[kind]
    host, config = record["HostConfig"], record["Config"]
    if not (
        record["Image"] == image
        and record["Name"] == "/" + name
        and config["Labels"][LABEL] == version(kind)
        and config["User"] == "65534:65534"
        and config["Entrypoint"] == [PYTHON]
        and not record["Mounts"]
        and not host["Binds"]
        and not host["Devices"]
        and not host["Privileged"]
        and not host["CapAdd"]
        and not host["PidMode"]
        and host["CapDrop"] == ["ALL"]
        and host["NetworkMode"] == "none"
        and host["IpcMode"] == "none"
        and host["ReadonlyRootfs"]
        and host["Tmpfs"] == {"/tmp": SCRATCH}
        and "no-new-privileges=true" in host["SecurityOpt"]
        and host["Memory"] == host["MemorySwap"] == p.memory * MIB
        and host["NanoCpus"] == int(p.cpus * 1e9)
        and host["PidsLimit"] == p.pids
        and host["LogConfig"]["Type"] == "none"
    ):
        raise IsolationError()


class Engine:
    def __init__(self, work):
        self.command = [_docker(), "--host", _endpoint(), "--config", work]
        self.options = {
            "cwd": work,
            "env": child_environment(work),
            "stderr": subprocess.DEVNULL,
        }

    def run(self, *args, timeout=4):
        result = subprocess.run(
            [*self.command, *args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            timeout=timeout,
            check=True,
            **self.options,
        )
        return result.stdout.decode("utf8").strip()

    def owned(self, name=""):
        rows = self.run(
            "ps",
            "--all",
            "--no-trunc",
            "--filter",
            f"label={LEASE}",
            "--filter",
            f"label={LABEL}",
            "--filter",
            f"name=^/{name or 'cts-[0-9a-f]{32}'}$",
            "--format",
            '{{.ID}} {{.Label "org.code-to-score.until"}} {{.Names}}',
        )
        for row in rows.splitlines():
            identity, expiry, found = row.split()
            if not (
                _ID.fullmatch(identity)
                and re.fullmatch("cts-[0-9a-f]{32}", found)
                and (not name or name == found)
            ):
                raise IsolationError()
            yield identity, int(expiry), found

    def remove(self, identity, name):
        self.run("rm", "--force", "--volumes", identity)
        if self.run("ps", "--all", "--quiet", "--filter", f"id={identity}") or list(
            self.owned(name)
        ):
            raise IsolationError()

    def reconcile(self):
        removed = 0
        for identity, expiry, name in self.owned():
            if expiry <= time():
                self.remove(identity, name)
                removed += 1
        return removed


@contextmanager
def _admit(kind):
    slot = _CAPACITY["model" if kind == "model" else "tools"]
    if _UNCERTAIN.is_set():
        raise CleanupRequired(
            "Check worker cleanup in runbooks/isolation.md before restarting."
        )
    if not slot.acquire(blocking=False):
        raise WorkerBusy("The isolated worker is busy. Try again after this turn.")
    try:
        yield
    finally:
        slot.release()


class Channel:
    def __init__(self, child, policy):
        self.child = child
        self.policy = policy
        self.sent = self.received = self.in_bytes = self.out_bytes = 0
        self.closed = False

    async def send(self, data):
        if self.closed or not self.policy.admit(data, self.sent):
            raise IsolationError()
        self.sent += 1
        self.in_bytes += len(data)
        try:
            self.child.stdin.write(data)
            await self.child.stdin.drain()
        except (OSError, RuntimeError):
            raise IsolationError() from None

    async def read(self):
        if self.closed or self.received >= self.policy.outputs:
            raise IsolationError()
        self.received += 1
        try:
            line = await self.child.stdout.readline()
        except (ValueError, OSError):
            raise IsolationError() from None
        if not line.endswith(b"\n") or len(line) > self.policy.response:
            raise IsolationError()
        self.out_bytes += len(line)
        return line


class Lease:
    """Own creation through removal, including cancellation before create returns."""

    def __init__(self, engine, kind):
        self.engine, self.kind = engine, kind
        self.name = f"cts-{secrets.token_hex(16)}"
        self.identity = self.child = self.channel = None
        self.attempted = self.removed = False
        self.phase = "image_selection"
        self.creation = None
        self.owner = asyncio.current_task()
        self.abandoned = False

    def create(self):
        image = image_id(os.environ.get(f"CTS_{self.kind.upper()}_IMAGE", ""))
        p = POLICIES[self.kind]
        self.phase = "expired_lease_check"
        self.engine.reconcile()
        self.phase = "image_inspection"
        config = json.loads(
            self.engine.run("image", "inspect", image, "--format", "{{json .Config}}")
        )
        self.phase = "image_review"
        if (
            config.get("Volumes")
            or config.get("OnBuild")
            or (config.get("Labels") or {}).get(LABEL) != version(self.kind)
        ):
            raise IsolationError("Rebuild the selected worker using runbooks/isolation.md.")
        self.phase = "container_create"
        self.attempted = True
        identity = self.engine.run(
            *_flags(self.name, self.kind),
            image,
            "-ISB",
            "/app/score/sandbox_boot.py",
            self.kind,
            str(p.cpus),
            str(p.memory * MIB),
            str(p.pids),
            str(p.seconds),
        )
        if not _ID.fullmatch(identity):
            raise IsolationError()
        self.identity = identity
        self.phase = "configured_policy"
        (record,) = json.loads(self.engine.run("container", "inspect", identity))
        _verify(record, image, self.kind, self.name)

    async def open(self):
        self.creation = asyncio.get_running_loop().run_in_executor(None, self.create)
        await asyncio.shield(self.creation)
        # A cancelled holder still owns the receipt, never a fresh process.
        if self.abandoned or self.owner.cancelling():
            raise asyncio.CancelledError
        self.phase = "worker_start"
        self.child = await asyncio.create_subprocess_exec(
            *self.engine.command,
            "start",
            "--attach",
            "--interactive",
            self.identity,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            limit=POLICIES[self.kind].response,
            **self.engine.options,
        )

    async def close(self, opening):
        with suppress(Exception, asyncio.CancelledError):
            await opening
        if self.creation:
            # An event loop shutdown also cancels open(), but its thread can
            # still receive a container ID. Keep the workspace through delivery.
            with suppress(Exception):
                await self.creation
        if self.channel:
            self.channel.closed = True
        if self.child:
            self.child.stdin.close()
        try:
            if self.identity:
                await asyncio.to_thread(self.engine.remove, self.identity, self.name)
            elif self.attempted:
                # A create timeout can lose its receipt. Reconcile by the unique name.
                rows = await asyncio.to_thread(lambda: list(self.engine.owned(self.name)))
                if not rows:
                    raise IsolationError()
                for identity, _, name in rows:
                    await asyncio.to_thread(self.engine.remove, identity, name)
            self.removed = self.attempted
        finally:
            if self.child:
                if self.child.returncode is None:
                    with suppress(ProcessLookupError):
                        self.child.kill()
                async with asyncio.timeout(2):
                    await self.child.communicate()


async def _release(lease, opening):
    task = asyncio.create_task(lease.close(opening))
    cancelled = None
    try:
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError as error:
                cancelled = error
        task.result()
    except (
        asyncio.CancelledError,
        OSError,
        subprocess.SubprocessError,
        LookupError,
        RuntimeError,
        ValueError,
        TypeError,
    ):
        _UNCERTAIN.set()
        raise CleanupRequired(
            "Cleanup needs review. Follow runbooks/isolation.md before restarting."
        ) from None
    if cancelled:
        raise cancelled


@contextmanager
def _setup_errors():
    try:
        yield
    except IsolationError:
        raise
    except (
        OSError,
        subprocess.SubprocessError,
        LookupError,
        ValueError,
        TypeError,
        AttributeError,
        RuntimeError,
    ):
        raise IsolationError() from None


@asynccontextmanager
async def job(kind):
    p = POLICIES[kind]
    started = monotonic()
    stage = "admission"
    outcome = "stopped"
    lease = None
    cleanup_review = False
    try:
        with _admit(kind):
            stage = "scratch"
            with _setup_errors():
                folder = private_directory("cts-job-")
            with folder as work:
                stage = "engine"
                with _setup_errors():
                    lease = Lease(Engine(work), kind)
                opening = asyncio.create_task(lease.open())
                try:
                    async with asyncio.timeout(p.seconds):
                        with _setup_errors():
                            await asyncio.shield(opening)
                            lease.phase = "effective_policy"
                            if await lease.child.stdout.readline() != b"READY\n":
                                raise IsolationError()
                        lease.channel = Channel(lease.child, p)
                        lease.phase = "exchange"
                        yield lease.channel
                        outcome = "returned"
                except TimeoutError:
                    outcome = "deadline"
                    raise
                except asyncio.CancelledError:
                    outcome = "cancelled"
                    raise
                finally:
                    lease.abandoned = True
                    await _release(lease, opening)
    except WorkerBusy:
        outcome = "busy"
        raise
    except CleanupRequired:
        cleanup_review = True
        raise
    except asyncio.CancelledError:
        outcome = "cancelled"
        raise
    finally:
        channel = lease.channel if lease else None
        cleanup = "not_needed"
        if cleanup_review:
            cleanup = "review"
        elif lease and lease.removed:
            cleanup = "removed"
        LOG.info(
            "worker role=%s stage=%s outcome=%s cleanup=%s in_bytes=%d out_bytes=%d elapsed_ms=%d",
            kind,
            lease.phase if lease else stage,
            outcome,
            cleanup,
            channel.in_bytes if channel else 0,
            channel.out_bytes if channel else 0,
            (monotonic() - started) * 1000,
        )


async def check(kind):
    async with job(kind):
        pass
    p = POLICIES[kind]
    print(f"{kind} · Linux policy verified · worker removed")
    print(
        f"UID 65534 · read-only root · loopback · {p.cpus} CPU · {p.memory} MiB · "
        f"{p.pids} processes · {p.seconds} s maximum"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "reap"])
    parser.add_argument("kind", nargs="?", choices=POLICIES)
    add_diagnostic_option(parser)
    args = parser.parse_args()
    if (args.action == "check") != bool(args.kind):
        parser.error("Use check with a worker kind, or reap by itself.")
    try:
        with diagnostic_logging(args.diagnostic_log):
            if args.kind:
                asyncio.run(check(args.kind))
            else:
                LOG.info("reap stage=expired_lease_check")
                try:
                    with private_directory("cts-reap-") as work:
                        removed = Engine(work).reconcile()
                except (OSError, ValueError, subprocess.SubprocessError):
                    LOG.info("reap stage=expired_lease_check cleanup=review")
                    raise
                LOG.info("reap stage=expired_lease_check outcome=finished")
                print("Expired workers removed:", removed)
    except IsolationError as error:
        parser.exit(1, f"{error}\n")
    except TimeoutError:
        parser.exit(1, "The worker timed out. Check engine resources in runbooks/isolation.md.\n")
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(
            1, "Check the local engine and worker setup in runbooks/isolation.md.\n"
        )


if __name__ == "__main__":
    main()
