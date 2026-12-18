"""One Ollama exchange in the model image. Only the Python standard library is needed.

Install this package, /bin/ollama and its CPU runner libraries in the image.
Stage the matching manifests and blobs in /models, readable by uid 65534.
No executable scratch, model writes or access to a host service is required.
"""

import json
import os
import subprocess
import sys
from base64 import b64decode, b64encode
from contextlib import closing
from http.client import HTTPConnection
from time import monotonic, sleep

# Discovery stops after step 1, readiness after step 3. A generated reply
# requires the same catalog and resident checks as the native adapter.
STEPS = (
    ("GET", "/api/tags"),
    ("GET", "/api/ps"),
    ("POST", "/api/show"),
    ("POST", "/api/chat"),
    ("GET", "/api/tags"),
    ("GET", "/api/ps"),
)
LIMITS = {"/api/tags": 262144, "/api/ps": 65536, "/api/show": 262144, "/api/chat": 8192}
REQUEST_BYTES = 4096
LINE = 6000


def permitted(step, method, url):
    """A request cannot choose a destination, reorder checks or extend the turn.

    >>> chat = "http://127.0.0.1:11434/api/chat"
    >>> [permitted(step, "POST", chat) for step in (3, 4, 5)]
    [False, True, False]
    """
    if not 1 <= step <= len(STEPS):
        return False
    expected, path = STEPS[step - 1]
    return method == expected and url == "http://127.0.0.1:11434" + path


def body_for(step, line):
    # The protocol carries a sequence number and an opaque body, never a URL
    # or headers. Reject truncation, extra messages and nonempty GET bodies.
    if len(line) > LINE or not line.endswith(b"\n"):
        raise ValueError
    serial, encoded = line[:-1].split(b" ", 1)
    if serial != str(step).encode():
        raise ValueError
    body = b64decode(encoded, validate=True)
    if len(body) > REQUEST_BYTES or bool(body) != (STEPS[step - 1][0] == "POST"):
        raise ValueError
    if body:
        data = json.loads(body.decode())
        if type(data) is not dict or type(data.get("model")) is not str:
            raise ValueError
        if step == 3:
            if data.keys() != {"model"}:
                raise ValueError
        elif (
            data.keys()
            - {"model", "stream", "options", "format", "messages", "tools", "think"}
            or data.get("stream") is not False
            or data.get("tools")
        ):
            raise ValueError
    return body


def request(step, body, process):
    method, path = STEPS[step - 1]
    with closing(HTTPConnection("127.0.0.1", 11434, timeout=45)) as client:
        # Retry only initial connection refusal while our own server starts.
        # Never retransmit a body, even if the server loses the response.
        until = monotonic() + 4
        while True:
            if process.poll() is not None:
                raise OSError
            try:
                client.connect()
                break
            except ConnectionRefusedError:
                if step != 1 or monotonic() >= until:
                    raise
                sleep(0.05)
        client.request(method, path, body, {"Content-Type": "application/json"})
        with client.getresponse() as response:
            if response.status != 200:
                return response.status, b""
            if response.getheader("Content-Encoding", "identity") != "identity":
                raise ValueError
            limit = LIMITS[path]
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError
            return 200, data


def serve(source, target, process):
    for step in range(1, len(STEPS) + 1):
        line = source.readline(LINE + 1)
        if not line:
            return
        status, result = request(step, body_for(step, line), process)
        target.write(f"{step} {status} ".encode() + b64encode(result) + b"\n")
        target.flush()
        if status != 200:
            return


def main():
    if sys.platform != "linux" or not sys.flags.isolated or os.geteuid() != 65534:
        raise ValueError
    # sandbox_boot arms the wall clock before starting the worker.
    process = subprocess.Popen(
        ["/bin/ollama", "serve"],
        env={
            "HOME": "/tmp",
            "TMPDIR": "/tmp",
            "PATH": "/usr/bin:/bin",
            "OLLAMA_HOST": "127.0.0.1:11434",
            "OLLAMA_MODELS": "/models",
            "OLLAMA_NO_CLOUD": "1",
            "OLLAMA_NOPRUNE": "1",
        },
        cwd="/tmp",
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        serve(sys.stdin.buffer, sys.stdout.buffer, process)
    finally:
        process.terminate()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=1)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 — errors can contain private material
        # No provider diagnostics, credentials or input material on either pipe.
        raise SystemExit(1) from None
