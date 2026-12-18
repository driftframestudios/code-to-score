"""Container PID 1. Refuse input until Linux reports the expected restrictions."""

import os
import runpy
import signal
import socket
import sys
from pathlib import Path


def restricted(cpu, memory, pids):
    limits = Path("/sys/fs/cgroup")
    status = dict(
        line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines()
    )
    quota, period = (limits / "cpu.max").read_text().split()
    scratch = os.statvfs("/tmp")
    flags = os.ST_NOEXEC | os.ST_NOSUID | os.ST_NODEV
    return (
        sys.flags.isolated
        and sys.flags.no_site
        and os.getuid() == os.getgid() == 65534
        and os.statvfs("/").f_flag & os.ST_RDONLY
        and scratch.f_flag & flags == flags
        and scratch.f_blocks * scratch.f_frsize <= 64 * 2**20
        and all(int(status[key], 16) == 0 for key in ("CapEff", "CapBnd", "CapPrm"))
        and int(status["NoNewPrivs"]) == 1
        and int(status["Seccomp"]) == 2
        and [name for _, name in socket.if_nameindex()] == ["lo"]
        and not Path("/var/run/docker.sock").exists()
        and int((limits / "memory.max").read_text()) == memory
        and int((limits / "memory.swap.max").read_text()) == 0
        and int((limits / "pids.max").read_text()) == pids
        and 0 < int(quota) == cpu * int(period)
    )


def main():
    kind, cpu, memory, pids, seconds = sys.argv[1:]
    # Linux treats PID 1 specially. A supervisor with an explicit handler
    # can terminate the namespace even while a worker blocks in native code.
    if os.getpid() != 1:
        raise SystemExit(1)
    signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
    signal.alarm(int(seconds))
    if not restricted(float(cpu), int(memory), int(pids)):
        raise SystemExit(1)
    os.environ.clear()
    os.environ.update(
        HOME="/tmp",
        PATH="/usr/bin:/bin",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        TMPDIR="/tmp",
    )
    sys.path.extend(["/app", "/usr/local/lib/python3.12/site-packages"])
    pid = os.fork()
    if pid:
        _, status = os.waitpid(pid, 0)
        os._exit(0 if status == 0 else 1)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    print("READY", flush=True)
    if kind == "phrase":
        line = sys.stdin.buffer.readline(4097)
        if len(line) > 4096 or not line.endswith(b"\n"):
            raise SystemExit(1)
        os.environ["SCORE_VIEW"] = line.decode("utf8")
        runpy.run_path("/app/score/stdio_server.py", run_name="__main__")
    else:
        module = {"model": "score.inference.model_worker", "mix": "score.mix_worker"}[kind]
        runpy.run_module(module, run_name="__main__")


if __name__ == "__main__":
    main()
