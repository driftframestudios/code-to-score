"""Open the local studio and manage only the runner started for this session."""

import os
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from .inference.models import RUNTIMES
from .operator_log import LOG


def _windows_folder(folder):
    """Ask Windows for the account or system directory independently of the shell."""
    import ctypes

    path = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, folder, None, 0, path) != 0:
        raise OSError("Cannot locate the Windows folder.")
    return Path(path.value)


def private_directory(prefix):
    # Ignore inherited temp paths too. Each child gets its own working directory.
    parent = _windows_folder(0x1C) if os.name == "nt" else Path("/tmp")
    return TemporaryDirectory(prefix=prefix, dir=parent.resolve(strict=True))


def child_environment(work):
    """Start with a private home and scratch space. Inherit no shell variables."""
    home = str(work)
    if os.name == "nt":
        windows = _windows_folder(0x24)
        return {
            "SystemRoot": str(windows),
            "PATH": str(windows / "System32"),
            "USERPROFILE": home,
            "LOCALAPPDATA": home,
            "APPDATA": home,
            "TEMP": home,
            "TMP": home,
        }
    return {"HOME": home, "TMPDIR": home, "PATH": "/usr/bin:/bin"}


def build_environment(work, root):
    if not Path(sys.executable).is_absolute() or os.pathsep in str(root):
        raise ValueError("Use a single checkout and its Python interpreter.")
    return dict(child_environment(work), PYTHONPATH=str(root), PYTHONNOUSERSITE="1",
                PYTHONSAFEPATH="1", PYTHONUTF8="1")


def _installations():
    if os.name == "nt":
        return (
            _windows_folder(0x1C) / "Programs/Ollama/ollama.exe",
            _windows_folder(0x26) / "Ollama/ollama.exe",
        )
    if sys.platform == "darwin":
        return (
            Path("/Applications/Ollama.app/Contents/Resources/ollama"),
            Path("/opt/homebrew/bin/ollama"),
            Path("/usr/local/bin/ollama"),
        )
    return (Path("/usr/local/bin/ollama"), Path("/usr/bin/ollama"))


def _reviewed_target(link, target):
    """Allow the installed executable or its Homebrew package.

    >>> link = Path("/opt/homebrew/bin/ollama")
    >>> package = Path("/opt/homebrew/Cellar/ollama/1.0")
    >>> [_reviewed_target(link, package / folder / "ollama") for folder in ("libexec", "tmp")]
    [True, False]
    """
    if target == link:
        return True
    cellar = link.parent.parent / "Cellar/ollama"
    return (
        link.parent.name == "bin"
        and target.is_relative_to(cellar)
        and len(target.relative_to(cellar).parts) == 3
        and target.parent.name in ("bin", "libexec")
        and target.name == "ollama"
    )


def installed_ollama():
    """Never search PATH, the checkout or the current directory."""
    for link in _installations():
        try:
            target = link.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        if _reviewed_target(link, target) and target.is_file() and os.access(target, os.X_OK):
            return target
    return None


def _model_store():
    if os.name == "nt":
        home = _windows_folder(0x28)
    else:
        import pwd

        home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    return home / ".ollama/models"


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


def start_ollama(work):
    port = RUNTIMES["Ollama"]
    if os.environ.get("OLLAMA_API_KEY"):
        LOG.info("runner stage=preferences outcome=credential_setting")
        print(
            "Use Quick mix. To connect to local Ollama, clear OLLAMA_API_KEY in the studio shell and restart."
        )
        return None
    if listening(port):
        LOG.info("runner stage=port outcome=listener_found")
        print(
            f"Found a listener on the Ollama port {port}. Check its local-only settings, then choose Find models."
        )
        return None
    try:
        executable = installed_ollama()
        if executable is None:
            LOG.info("runner stage=executable outcome=installation_needed")
            print(
                "Use Quick mix while you install Ollama, or use --no-runner with a service you manage."
            )
            return None
        env = child_environment(work)
        env.update(
            OLLAMA_HOST=f"127.0.0.1:{port}",
            OLLAMA_NO_CLOUD="1",
            OLLAMA_MODELS=str(_model_store()),
        )
        return subprocess.Popen(
            [executable, "serve"],
            cwd=work,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, KeyError):
        LOG.info("runner stage=launch outcome=failed")
        print(
            "Use Quick mix while you check the Ollama installation. See docs/setup.md for local runner setup."
        )
        return None


def _stop(process):
    reaped = False
    try:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)
        reaped = True
    except subprocess.TimeoutExpired:
        pass
    finally:
        # An interruption during graceful shutdown must still reach the final wait.
        if not reaped:
            try:
                process.kill()
            finally:
                process.wait(timeout=5)


@contextmanager
def local_runner(provider):
    """Only a process created by this invocation belongs to its shutdown path."""
    if provider != "Ollama":
        yield
        return
    with private_directory("code-to-score-runner-") as work:
        process = start_ollama(work)
        if process is None:
            yield
            return
        try:
            until = monotonic() + 5
            while process.poll() is None and monotonic() < until:
                if listening(RUNTIMES["Ollama"]):
                    LOG.info("runner stage=startup outcome=listener_found")
                    print("Started Ollama in local-only mode. Choose Find models to read its list.")
                    break
                sleep(0.1)
            else:
                outcome = "runner_exited" if process.poll() is not None else "still_starting"
                LOG.info("runner stage=startup outcome=%s", outcome)
                print("Use Quick mix. Check the Ollama service, then choose Find models.")
            yield
        finally:
            _stop(process)
