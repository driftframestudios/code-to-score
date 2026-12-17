"""Open the local studio and manage only the runner started for this session."""

import os
import shutil
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep

from .inference.models import RUNTIMES


def open_studio(address: str) -> None:
    """Keep the running studio available when the desktop declines a new tab."""
    try:
        if sys.platform == "darwin":
            # Launch Services knows the default browser. Ask it once, even on Macs
            # where browser automation is unavailable.
            opened = (
                subprocess.run(
                    ["/usr/bin/open", address],
                    check=False,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=8,
                ).returncode
                == 0
            )
        else:
            import webbrowser

            opened = webbrowser.open(address)
    except (OSError, subprocess.TimeoutExpired):
        opened = False
    if not opened:
        print(f"The studio is running. Open {address} in your browser.", flush=True)


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.2):
            return True
    except OSError:
        return False


def start_ollama():
    port = RUNTIMES["Ollama"]
    if os.environ.get("OLLAMA_API_KEY"):
        print("Use Quick mix for local rules. For Ollama, start from a shell with OLLAMA_API_KEY unset.")
        return None
    if listening(port):
        print(
            f"Using the service on 127.0.0.1:{port}. Check its local-only settings, then choose Find models."
        )
        return None
    # Pick an installation on PATH, outside the working directory, even on Windows.
    executable = shutil.which("ollama.exe" if os.name == "nt" else "ollama")
    if not executable or Path(executable).resolve().parent == Path.cwd().resolve():
        print("Use Quick mix for local rules, or choose an installed runner in Free Play.")
        return None
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("OLLAMA_") or k == "OLLAMA_MODELS"
    }
    env.update(OLLAMA_HOST=f"127.0.0.1:{port}", OLLAMA_NO_CLOUD="1")
    try:
        return subprocess.Popen(
            [executable, "serve"],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        print("Ollama could not start. Choose Quick mix or another runner.")
        return None


@contextmanager
def local_runner(provider):
    """Only a process created by this invocation belongs to its shutdown path."""
    process = start_ollama() if provider == "Ollama" else None
    try:
        if process is not None:
            until = monotonic() + 5
            while process.poll() is None and monotonic() < until:
                if listening(RUNTIMES["Ollama"]):
                    print(
                        "Ollama is listening in local-only mode. In Free Play, choose Find models."
                    )
                    break
                sleep(0.1)
            else:
                print(
                    "Use Quick mix. Check the runner, then choose Find models."
                )
        yield
    finally:
        if process is not None:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
