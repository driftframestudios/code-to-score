"""Stream an explicit source inventory to a local Docker build, one role at a time."""

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

from score.isolation_policy import LABEL, POLICIES, ROOT, image_id, sources, version
from score.launcher import private_directory
from score.operator_log import LOG, add_diagnostic_option, diagnostic_logging
from score.sandbox import Engine

PYTHON = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"


def inventory(kind, engine, model_base=None):
    if kind == "model":
        # A private local tag is required. Check its identity before AND after build.
        base = "cts-ollama-base:local"
        expected = image_id(model_base or "")
        (cfg,) = json.loads(engine.run("image", "inspect", base))
        if (
            cfg["Id"] != expected
            or cfg["Config"].get("OnBuild")
            or cfg["Config"].get("Volumes")
        ):
            raise ValueError("Check the private model base ID.")
    else:
        base = PYTHON
    recipe = [f"FROM {base}"]
    if kind == "mix":
        uv = shutil.which("uv")
        if not uv or not Path(uv).is_absolute():
            raise ValueError("Install uv on an absolute search path.")
        lock = subprocess.check_output(
            [
                uv,
                "export",
                "--python",
                sys.executable,
                "--offline",
                "--locked",
                "--extra",
                "mcp",
                "--no-dev",
                "--no-emit-project",
                "--no-header",
                "--no-annotate",
            ],
            cwd=ROOT.parent,
            env=engine.options["env"],
            stdin=subprocess.DEVNULL,
        )
        yield "requirements.txt", lock
        recipe.extend(
            [
                "COPY requirements.txt /build/",
                (
                    "RUN python -I -m pip install --isolated --no-cache-dir --no-compile "
                    "--only-binary=:all: --require-hashes -r /build/requirements.txt"
                ),
            ]
        )
        recipe.append("COPY tools/ /app/tools/")
    recipe += [
        "COPY score/ /app/score/",
        "USER 65534:65534",
        f"LABEL {LABEL}={version(kind)}",
    ]
    yield "Dockerfile", ("\n".join(recipe) + "\n").encode()
    yield from sources(kind)


def build(engine, kind, model_base=None):
    LOG.info("image role=%s stage=prepare", kind)
    context = io.BytesIO()
    with tarfile.open(fileobj=context, mode="w") as archive:
        for name, data in inventory(kind, engine, model_base):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o444
            archive.addfile(info, io.BytesIO(data))
    tag = f"cts-{kind}:local"
    work = Path(engine.options["cwd"])
    # The builder gets the same local endpoint and empty CLI configuration.
    # Homebrew installs its CLI plugin outside Docker's default search path.
    plugin = Path("/opt/homebrew/bin/docker-buildx")
    if plugin.is_file():
        (work / "cli-plugins").mkdir()
        (work / "cli-plugins/docker-buildx").symlink_to(plugin.resolve(strict=True))
    LOG.info("image role=%s stage=build", kind)
    subprocess.run(
        [*engine.command, "build", "--pull=false", "-t", tag, "-"],
        input=context.getvalue(),
        stdout=sys.stderr,
        check=True,
        cwd=work,
        env=engine.options["env"],
        timeout=600,
    )

    def inspect(image, field):
        return engine.run("image", "inspect", image, "--format", field)

    LOG.info("image role=%s stage=inspect", kind)
    identity = image_id(inspect(tag, "{{.Id}}"))
    if kind == "model":
        layers = inspect(model_base, "{{json .RootFS.Layers}}")

        expected = json.loads(layers)
        actual = json.loads(inspect(identity, "{{json .RootFS.Layers}}"))
        if not expected or actual[: len(expected)] != expected:
            raise ValueError("Review the staged model layers.")
    LOG.info("image role=%s stage=inspect outcome=ready", kind)
    print(f"CTS_{kind.upper()}_IMAGE={identity}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=POLICIES)
    parser.add_argument("--model-base", help="Full local ID of cts-ollama-base:local")
    add_diagnostic_option(parser)
    args = parser.parse_args()
    with diagnostic_logging(args.diagnostic_log):
        LOG.info("image role=%s stage=engine", args.kind)
        try:
            with private_directory("cts-build-") as work:
                build(Engine(work), args.kind, args.model_base)
        except subprocess.TimeoutExpired:
            LOG.info("image role=%s outcome=deadline", args.kind)
            parser.exit(1, "The image preparation timed out. Check the selected engine and its limits.\n")
        except (OSError, ValueError, subprocess.SubprocessError):
            LOG.info("image role=%s outcome=stopped", args.kind)
            parser.exit(
                1, "The image is unavailable. Read the build output and check runbooks/isolation.md.\n"
            )
