"""Shared contract for the offline image builder and local broker."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABEL = "org.code-to-score.worker"
LEASE = "org.code-to-score.until"
MIB = 1 << 20


@dataclass(frozen=True)
class Policy:
    cpus: float
    memory: int  # MiB, including temporary storage
    pids: int
    seconds: int
    inputs: int
    outputs: int
    request: int
    response: int

    def admit(self, frame, sent):
        r"""Each complete line counts, including the initial projection.

        >>> p = POLICIES["mix"]
        >>> [p.admit(b"{}\n", sent) for sent in (3, 4)]
        [True, False]
        >>> p.admit(b"{}\n{}\n", 0)
        False
        """
        return (
            sent < self.inputs
            and 1 < len(frame) <= self.request
            and frame.endswith(b"\n")
            and frame.count(b"\n") == 1
            and b"\r" not in frame
        )


POLICIES = {
    "phrase": Policy(0.5, 128, 16, 8, 9, 8, 4096, 4096),
    "mix": Policy(1, 512, 32, 30, 4, 3, 2048, 65536),
    "model": Policy(2, 8192, 128, 45, 6, 6, 6000, 409600),
}

# The build context consists only of this list and the mix dependency lock.
MODULES = {
    "phrase": "stdio_server",
    "model": "inference/__init__ inference/model_worker",
    "mix": """accompaniment afterglow_cues afterglow_voices arpeggio band clock compact
    compose deadline_parts directions drop_context export film_arrangement freeplay gallery
    inference/__init__ inference/protocol inference/replies mcp_mix mix_trace mix_worker
    motifs reference/__init__ reference/duet reference/instruments reference/lesson
    reference/music routes second_wind_score second_wind_voices soundscapes tapes topics
    window_seat""",
}


def sources(kind):
    names = [
        f"score/{name}.py" for name in ["__init__", "sandbox_boot", *MODULES[kind].split()]
    ]
    if kind == "mix":
        names.extend(
            ["tools/bumpers/cues.py", "tools/scores/__init__.py", "tools/scores/chart.py"]
        )
    for name in names:
        path = ROOT.parent / name
        if path.resolve() != path:
            raise ValueError("Review the worker source path.")
        yield name, path.read_bytes().replace(b"\r\n", b"\n")


def version(kind):
    digest = hashlib.sha256()
    for name, content in sources(kind):
        digest.update(name.encode() + b"\0" + hashlib.sha256(content).digest())
    if kind == "mix":
        digest.update((ROOT.parent / "uv.lock").read_bytes().replace(b"\r\n", b"\n"))
    return f"{kind}-{digest.hexdigest()}"


def image_id(value):
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", value):
        raise ValueError("Select a reviewed local image by its full ID.")
    return value
