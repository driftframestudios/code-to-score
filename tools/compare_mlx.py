"""Compare Window Seat replies from one verified local MLX checkpoint on Apple silicon."""

import argparse
import hashlib
import json
import multiprocessing
import os
import platform
from contextlib import closing
from importlib.metadata import version
from pathlib import Path
from time import monotonic

from score.briefs import BRIEFS, EXAMPLES
from score.context import Selection
from score.gateway import messages
from score.library import Library, examples
from score.session_store import ORIGINAL, session
from score.suggestion import Request, propose, source

REVISION = "545dc4251c05440727734bcd94334791f6ab0192"
SNAPSHOT = "59b22c6e0bc86bf36eca88dd05388a412ea393ab6e05f0cebff2f6cd81f093d0"
FILES = {
    "added_tokens.json",
    "config.json",
    "merges.txt",
    "model.safetensors",
    "model.safetensors.index.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "vocab.json",
}
REVIEW_SECONDS = 45
BAR_SECONDS = 2
PREDICT = 96
CONTEXT = 2048


def verify(folder):
    """Accept a complete local snapshot before the MLX loader can resolve a name."""
    if (
        not folder.is_dir()
        or any(c in str(folder) for c in "*?[")
        or {p.name for p in folder.iterdir()} != FILES
    ):
        raise ValueError("Use the reviewed Qwen3 folder with just the nine data files.")
    manifest = hashlib.sha256()
    for name in sorted(FILES):
        path = folder / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 4_607_835_174:
            raise ValueError("Use regular files in the reviewed model folder.")
        with path.open("rb") as stream:
            manifest.update(
                name.encode() + b"\0" + hashlib.file_digest(stream, "sha256").digest()
            )
    if manifest.hexdigest() != SNAPSHOT:
        raise ValueError("The model files differ from the approved revision.")


def candidate(request, allowed, text, finish):
    """A complete answer can be playable yet miss the requested rhythm.

    >>> req = Request("pilot", 0, 9, "push")
    >>> candidate(req, (49, 57), '{"source_bar":49}', "stop")
    ('alternate', 49)
    >>> candidate(req, (49, 57), '{"source_bar":57}', "length")
    ('incomplete', None)
    >>> candidate(req, (49,), '{"source_bar":57}', "stop")
    ('invalid', None)
    """
    if finish != "stop":
        return "incomplete", None
    try:
        propose(request, ORIGINAL, allowed, text)
        chosen = source(request, allowed, text)
    except ValueError:
        return "invalid", None
    return ("target" if chosen == EXAMPLES[request.mood] else "alternate"), chosen


def _ms(seconds):
    return round(seconds * 1000, 2)


def trial(mx, runner, selection, task, weights):
    from mlx_lm import stream_generate

    mx.reset_peak_memory()
    start = monotonic()
    model, tokenizer = weights()
    loaded = monotonic()
    req = Request("pilot", 0, 9, task)
    packet = json.loads(selection.pack(req).content)
    allowed = tuple(row["bar"] for row in packet["examples"])
    chat = [
        {"role": "user" if role == "human" else role, "content": text}
        for role, text in messages(packet)
    ]
    prompt = tokenizer.apply_chat_template(
        chat, tokenize=True, add_generation_prompt=True, enable_thinking=False
    )
    if len(prompt) + PREDICT > CONTEXT:
        raise ValueError("The brief exceeds the comparison context.")
    packed = monotonic()
    text = ""
    first = None
    with closing(stream_generate(model, tokenizer, prompt, max_tokens=PREDICT)) as stream:
        for part in stream:
            if first is None:
                first = monotonic()
            text += part.text
            if len(text.encode()) > 256:
                break
    generated = monotonic()
    if first is None:
        raise ValueError("The model returned an empty stream.")
    result, chosen = (
        candidate(req, allowed, text, part.finish_reason)
        if len(text.encode()) <= 256
        else ("oversize", None)
    )
    finished = monotonic()
    elapsed = finished - start
    valid = result in ("target", "alternate") and elapsed < REVIEW_SECONDS
    return (model, tokenizer), {
        "task": task,
        "pass": runner,
        "result": result,
        "valid": valid,
        "source_bar": chosen if valid else None,
        "load_ms": _ms(loaded - start) if runner == "cold" else None,
        "pack_ms": _ms(packed - loaded),
        "first_token_ms": _ms(first - start),
        "prefill_ms": _ms(part.prompt_tokens / part.prompt_tps),
        "decode_ms": _ms(generated - first),
        "validation_ms": _ms(finished - generated),
        "elapsed_ms": _ms(elapsed),
        "usable_ms": _ms(elapsed) if valid else None,
        "missed_entry": not valid or elapsed >= BAR_SECONDS,
        "prompt_tokens": len(prompt),
        "output_tokens": part.generation_tokens,
        "mlx_peak_bytes": mx.get_peak_memory(),
    }


def _pair(folder, task, send):
    """Each new worker loads once and repeats the brief with resident weights."""
    import mlx.core as mx
    from mlx_lm import load

    mx.set_memory_limit(8 << 30)
    mx.set_cache_limit(256 << 20)
    with send, Library() as lib, session(Path(":memory:")) as db:
        verify(folder)
        lib.rebuild(examples())
        selection = Selection(db, lib)

        def cold():
            return load(
                str(folder),
                tokenizer_config={"local_files_only": True},
                trust_remote_code=False,
            )

        weights, result = trial(mx, "cold", selection, task, cold)
        send.send(result)
        _, result = trial(mx, "warm", selection, task, lambda: weights)
        send.send(result)


def pair(folder, task):
    """Stop an unresponsive model between tasks, including a stalled native call."""
    ctx = multiprocessing.get_context("spawn")
    receive, send = ctx.Pipe(duplex=False)
    worker = ctx.Process(target=_pair, args=(folder, task, send))
    with receive:
        worker.start()
        send.close()
        try:
            for state in ("cold", "warm"):
                if not receive.poll(REVIEW_SECONDS):
                    raise TimeoutError(f"{task} {state} exceeded the review window.")
                yield receive.recv()
        finally:
            worker.join(timeout=1)
            if worker.is_alive():
                worker.kill()
                worker.join()
            worker.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--run", action="store_true", help="Run cold and warm replies.")
    args = parser.parse_args()
    os.environ.update(
        HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1"
    )
    try:
        folder = args.folder.resolve()
        verify(folder)
        if platform.system() != "Darwin" or platform.machine() != "arm64":
            raise ValueError("Use an Apple silicon Mac for this comparison.")
        import mlx.core as mx
        from mlx_lm import stream_generate

        if (
            not callable(stream_generate)
            or not mx.metal.is_available()
            or version("mlx-lm") != "0.32.2"
        ):
            raise ValueError("Check Metal and the MLX LM version.")
        report = {
            "revision": REVISION,
            "mlx": version("mlx"),
            "mlx_lm": version("mlx-lm"),
            "transformers": version("transformers"),
            "metal": True,
            "entry_seconds": BAR_SECONDS,
            "review_seconds": REVIEW_SECONDS,
            "context_tokens": CONTEXT,
            "max_output_tokens": PREDICT,
        }
        if args.run:
            report["results"] = [row for task in BRIEFS for row in pair(folder, task)]
    except (ImportError, EOFError, OSError, ValueError) as error:
        parser.exit(1, f"Check the local MLX setup. {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
