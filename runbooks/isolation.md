# Choose where tools and models run

Start with **recorded playback** if you want to explore the studio. Run this from the repository root after [installing Git and uv](../docs/setup.md).

```sh
uv run --locked --extra local python -m score.live --recorded-only --no-browser
```

Open the printed address. The server provides the players and recordings. It skips model settings, discovery and inference. The first setup can download Python and locked dependencies. Once cached, add `--offline` immediately after `uv run` to keep dependency resolution local.

| Goal | Choice | What to expect |
| --- | --- | --- |
| Use a trusted native model | `score.live` or `score.live --no-runner` | The first can start Ollama. Choose the second to use an existing service with its own settings. The runner retains its OS permissions. |
| Restrict the phrase reader | `score.stdio --isolated` | One worker receives the approved excerpt and candidate phrases. The host renders the audio. |
| Restrict mix tools | `score.producer --isolated` or `score.mcp --mix call=036 --isolated` | The worker sees the musical settings. The producer can also use `--model`, which selects a **separate native** service. |
| Restrict studio inference | `score.live --isolated-model` | An isolated Ollama service handles each exchange using a prepared CPU image. The host still runs the studio. |

The owner chooses each boundary. Use a trusted repository, Docker client, local engine and reviewed images. A machine running an unfamiliar model loader or third-party code needs its own dedicated VM and a separate security review. [Review the assumptions and timings](../planning/local-isolation.md).

## Setup

The Python studio, browser, and tool controller stay on the operator’s machine. Docker runs a fresh Linux worker for the selected operation. The host holds the engine connection, source access, and edit authority. The worker receives the permitted input through a pipe. Its only network interface is loopback inside the worker.

Choose a dedicated engine running Linux containers with cgroup v2, seccomp and enforced CPU, memory, swap and process limits. The controller needs the engine socket. Keep that socket on the trusted host. Build the worker images locally and keep them private. Use the [delivery guide](../docs/delivery.md) to package the public studio.

1. Choose **one** of these local endpoints. Compare `docker context inspect` with your engine settings. A Unix socket can forward to a remote engine. Verify who owns it and where it terminates.
2. Build only the workers you need. The tool builds may fetch a pinned Python image and locked wheels. Use a trusted uv installation with an absolute executable path. The broker invokes Docker with an explicit local endpoint and empty client settings.
3. Copy each full image ID printed by the build into the matching variable in this shell. The broker checks that ID and the worker source version on each launch. Keep the values outside project files.
4. Start with the synthetic checks. If a check stops, use [recovery](#recover-a-stopped-run) before sharing any score.

### macOS

Use [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) with a local Unix socket or a separate [Colima profile](https://colima.run/docs/commands/). For a new Colima tool profile with two CPUs and 2 GiB of memory, use the following commands. Use a fresh profile name if this one exists. Review [profile settings](https://github.com/abiosoft/colima/blob/v0.10.3/embedded/defaults/colima.yaml) before launch.

```sh
colima start --profile score-tools --runtime docker --cpu 2 --memory 2 --disk 8 --mount=none --port-forwarder=none --ssh-agent=false --ssh-config=false --activate=false
export CTS_DOCKER_HOST="unix://$HOME/.colima/score-tools/docker.sock"
```

A custom Colima home changes the path. Confirm the profile with `docker --host "$CTS_DOCKER_HOST" info`. Stop it with `colima stop --profile score-tools` when finished. The profile above is sized for phrase and mix tools. For the model, allocate enough VM memory for the engine and the worker’s runtime, weights and working buffers. Choose a Linux image and libraries that match the guest architecture. On Apple silicon, use native arm64 for the reference run and record emulated amd64 timings separately. Native Apple acceleration remains available through a trusted [host runner](../docs/local-models.md).

### Windows

Use [Docker Desktop with Linux containers](https://docs.docker.com/desktop/features/wsl/). In PowerShell select the local named pipe in use, either `npipe:////./pipe/docker_engine` or `npipe:////./pipe/dockerDesktopLinuxEngine`.

```powershell
$env:CTS_DOCKER_HOST = 'npipe:////./pipe/docker_engine'
docker --host $env:CTS_DOCKER_HOST info
```

In WSL with an integrated Linux client, keep the checkout and Python environment in that distribution and follow the Linux instructions. Restrict integration to the distributions you trust. The worker uses the Linux guest kernel. [WSL settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) set the VM’s processor and memory allocation. Check the selected endpoint, guest architecture and controller limits from the shell that will run the broker.

### Linux

Prefer a dedicated [rootless engine](https://docs.docker.com/engine/security/rootless/) with systemd and [delegated controllers](https://docs.docker.com/engine/security/rootless/tips/). Set the variable to its actual socket, for example `export CTS_DOCKER_HOST="unix://$XDG_RUNTIME_DIR/docker.sock"`. For a dedicated system engine, the usual path is `unix:///var/run/docker.sock`. Give only a trusted operator access to a system daemon. Verify the local engine with `docker --host "$CTS_DOCKER_HOST" info`. `docker info` describes the engine. The worker check reads the effective controls in the running guest, including delegated CPU, memory and process limits.

### Size the engine and worker

The [worker policies](../planning/local-isolation.md#operating-limits) list CPU, memory, process and time ceilings. CPU quota limits time on the processor. It leaves scheduling and latency to the host. On Docker Desktop or Colima, the VM also needs room for its engine and other jobs. On Linux, workers share the host kernel and the resources of the selected engine.

The model download size describes storage. Budget working memory for the runtime and its context cache as well as the weights. On the isolated path each exchange starts a fresh worker. A catalog scan, model reply and worker removal have separate deadlines. Use a smaller approved model when repeatable cold starts exceed the reply window. Record the engine, architecture and cold or warm state when comparing timings. [Docker resource limits](https://docs.docker.com/engine/containers/resource_constraints/) · [Multi-platform images](https://docs.docker.com/build/building/multi-platform/)

### Prepare and verify the tools

```sh
uv run --locked python -B -m tools.build_worker phrase
uv run --locked python -B -m tools.build_worker mix
```

For each output assignment, use `export CTS_PHRASE_IMAGE='sha256:…'` and `export CTS_MIX_IMAGE='sha256:…'` in a Unix shell. In PowerShell use `$env:CTS_PHRASE_IMAGE = 'sha256:…'` and `$env:CTS_MIX_IMAGE = 'sha256:…'`. Replace each example value with the full ID.

```sh
uv run --locked python -m score.sandbox check phrase
uv run --locked python -m score.sandbox check mix
uv run --locked --extra mcp python -B -m tools.check_isolation
```

The first two commands check the execution environment and remove the worker. The third compares both audio exports and all five tool results, then exercises withdrawal, cancellation and retry. Use the following commands for a single comparison.

```sh
uv run --locked python -m score.stdio 89 --isolated
uv run --locked --extra mcp python -m score.producer --mix call=036 --goal space --isolated
```

Expect eighths 1 and 4 for the phrase, then a reply at eighth 7 for the mix. For an [external MCP client](../score/stdio.md#choose-where-the-tools-run), pass the two required settings, `CTS_DOCKER_HOST` and `CTS_MIX_IMAGE`, to the trusted host process. The client owns any onward sharing. The host permits three reads per connection and starts a fresh worker on each read. Saved-session edits, previews and rendering stay on the host.

## Isolate Ollama

This is an advanced path for a reviewed CPU runtime. The operator supplies a private local base image. Obtain approval for the runner, weights and model terms before staging them. The [model worker](../score/inference/model_worker.py) expects a Linux Python 3.12 base with `/usr/local/bin/python3.12`, the executable `/bin/ollama`, its CPU libraries, and approved manifests and blobs under `/models` readable by UID 65534. Choose a release that runs with a read-only root and non-executable scratch.

Start from the pinned Python image in [the builder](../tools/build_worker.py). Stage the reviewed runtime and only the selected model tree in a new, private directory. For an installation with the standard Ollama archive layout, the Dockerfile can use these instructions, substituting the reviewed base digest. Check library paths for your distribution.

```dockerfile
FROM python:3.12-slim@sha256:<reviewed-digest>
COPY bin/ollama /bin/ollama
COPY lib/ollama/ /lib/ollama/
COPY models/manifests/ /models/manifests/
COPY models/blobs/ /models/blobs/
```

Keep SSH keys, runner settings and unrelated models outside that directory. Build the base on the same trusted engine with `docker --host "$CTS_DOCKER_HOST" build --network=none -t cts-ollama-base:local .` from the staging directory. In PowerShell substitute `$env:CTS_DOCKER_HOST`. Check the full ID with `docker --host "$CTS_DOCKER_HOST" image inspect cts-ollama-base:local --format '{{.Id}}'`. Treat the image and build cache as copies of the model. The owner controls retention and deletion.

Back at the checkout, use the actual ID in `uv run --locked python -B -m tools.build_worker model --model-base sha256:…`. Set `CTS_MODEL_IMAGE` to the resulting worker ID using the same shell syntax as above.

```sh
uv run --locked python -m score.sandbox check model
uv run --locked --extra local python -m score.live --isolated-model --no-browser
```

The policy check verifies containment. **Free Play → Local AI studio → Find models** checks the service. Choose a model and **Test and use** sends a fixed example. The selection lasts for this session. Compact and Standard are the available profiles. Allow room for the runtime beneath the 8 GiB limit. Cold loads count against each request’s deadline. A failed check leaves Quick mix available.

## Recover a stopped run

- **Engine or image unavailable.** Check the selected local endpoint, cgroup controllers and full image ID. Rebuild the affected image after worker source or mix dependency changes. A job uses local images only.
- **Access changed or reply invalid.** Preserve the original take. Confirm the current selection and grant before starting a new turn.
- **Busy or slow.** Let the pending job finish. The broker admits one model job and two tool jobs per Python process. Use a smaller approved model if a cold start consumes the reply window.
- **Cleanup needs review.** Pause attempts. Inspect `docker --host "$CTS_DOCKER_HOST" ps -a --filter label=org.code-to-score.until` on the chosen engine. Let the lease expire, then run `uv run --locked python -m score.sandbox reap`. Check the same list again before restarting the studio. Expiry adds 20 seconds to the worker limit. A later isolated launch also reconciles expired jobs. If the engine is unreachable, keep the status unresolved until the operator checks it. Preserve other workloads.

For a review, record the mode, policy check, elapsed time, request and response sizes, refusal category and cleanup result. The `score.sandbox` logger emits counts and elapsed time at INFO. Keep prompts, raw responses, model files, engine addresses and personal paths private.
