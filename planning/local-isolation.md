# What a local agent can reach

**Decision · 18 December 2026.** Keep recorded playback simple. Give the operator separate choices for tools and model inference. Use short-lived Linux containers for reviewed workers on a trusted local engine. Run unfamiliar workloads behind a separate guest kernel on a dedicated VM. [Setup, verification and recovery](../runbooks/isolation.md).

## What changed the design

At [the original revision](https://github.com/driftframestudios/code-to-score/tree/018c6f9), a launcher-managed model inherited most shell settings. Python’s [isolated mode](https://docs.python.org/3.12/using/cmdline.html#cmdoption-I) narrowed imports. An isolated interpreter with an empty environment could still read a synthetic file outside its working folder. In a container with host mounts disabled, the marker was absent. The model service needs an independent boundary even when its callers validate every field.

The [MCP security guidance](https://modelcontextprotocol.io/specification/latest/basic/security_best_practices) covers local execution risks. [Sandboxing experience from coding agents](https://www.anthropic.com/research/claude-code-sandboxing) illustrates why file and network restrictions work together. In this studio, one process can request a read, another supplies the record and a third might publish a preview. Limiting a registry entry to a read leaves the process’s other permissions to the operating system.

| Review question | Implementation | Evidence to ask for |
| --- | --- | --- |
| Who can contact the model? | [Recorded mode](../score/live.py) registers static pages. Native startup uses an explicit child environment and an installed executable. A separately managed service retains its own policy. | Inspect the registered routes and listen for traffic with a synthetic service already present. |
| What can leave the host? | The [phrase reader](../score/stdio.py) receives selected notes and granted candidates. The [mix client](../score/producer.py) passes parsed settings and bounded arguments. | Withdraw permission during admission, then after dispatch. Expect zero input in the first case and zero accepted results in the second. |
| Which control is enforced? | The [broker](../score/sandbox.py) checks the local image, role and effective Docker configuration. The [supervisor](../score/sandbox_boot.py) checks Linux credentials, capabilities, seccomp, filesystem, interfaces and cgroups before releasing the channel. | A missing CPU limit or unexpected mount stops admission. A policy check precedes a functional comparison. |
| What can a bad reply change? | The host independently computes the permitted results, verifies notes, links, types and timing, and retains the only save path. | Change a pitch or link in a fixture. Confirm the current score remains available and the preview stops. |
| Who owns a late job? | The host holds the creation receipt through cancellation. The container’s PID 1 supervises a child and has an explicit alarm. The broker removes the job by ID and reconciles expired leases. | Cancel while creation is pending. Leave a second worker unattended. Check termination and removal separately. |
| Can a model choose an endpoint? | The [transport](../score/inference/isolated.py) forwards only numbered frames. The [model worker](../score/inference/model_worker.py) fixes the order of catalog, residency, model detail, chat and repeat checks on its own loopback. | Reject changed identity, redirected responses, oversized requests, supplied credentials and model tool calls. Verify a new session starts with a fresh soundcheck. |

## Operating limits

[Docker defaults](https://docs.docker.com/engine/containers/resource_constraints/) leave CPU and memory unconstrained. Each [policy](../score/isolation_policy.py) limits both. The controller admits two tool jobs and one model job per Python process. Independent processes share the engine’s resources. A multi-user service would need admission control across clients.

| Worker | CPU | Memory | Processes | Maximum life | Input / output per line | Maximum lines in / out |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Phrase | 0.5 | 128 MiB | 16 | 8 s | 4,096 / 4,096 bytes | 9 / 8 |
| Mix | 1 | 512 MiB | 32 | 30 s | 2,048 / 65,536 bytes | 4 / 3 |
| Model | 2 | 8 GiB | 128 | 45 s | 6,000 / 409,600 bytes | 6 / 6 |

Invocation deadlines can be shorter. Cleanup can take longer. Each worker has a read-only root, a fresh 64 MiB non-executable temporary filesystem and [loopback networking](https://docs.docker.com/engine/network/drivers/none/). The model job runs Ollama with [cloud features disabled](https://docs.ollama.com/faq) and pre-staged weights. The three roles use separate images. The host owns [the Docker socket](https://docs.docker.com/engine/security/), project, database, grants, rendering and player. The [image builder](../tools/build_worker.py) sends a fixed file list. The mix build installs binary packages with hashes from the lock. Staging uses dependency networks separately from job execution.

## Measurements

Five paired runs on one Apple silicon Mac, Colima 0.10.3, Docker Engine 29.5.2, two vCPUs, 2 GiB VM, cgroup v2. The VM and images were warm. Each run started a new Python interpreter for the harness, ran the native path first and launched a fresh container per isolated comparison. Times include startup, verification and cleanup. Phrase times include both WAV renders. Mix times include host validation. The first mix pays for SDK imports. The next reuses them. These are medians for this run. Use more samples and alternate order for a latency budget.

| Synthetic workload | Native median | Isolated median | Result |
| --- | ---: | ---: | --- |
| Bar 89 | 27 ms | 255 ms | Identical WAV, eighths 1 and 4 |
| Bar 93 | 23 ms | 284 ms | Identical WAV, eighth 3 |
| Reply and groove | 191 ms | 811 ms | Same answer at eighth 7 and same mix link |
| Arpeggio, drop and arrangement | 3 ms | 810 ms | Same first pitch 66 and same transition from bar 8 to 1 |

[Repeat the comparison](../tools/check_isolation.py). The first integrated mix image passed the policy check but omitted three imported score modules. The functional probe exposed the gap. The build now includes those three files. Two deadline trials and a cancellation left the next job usable. With the controller absent, the phrase supervisor exited at eight seconds. The reaper left the unexpired job alone and removed it after expiry. The dedicated engine then listed zero containers and volumes.

A synthetic Ollama-compatible service inside the model image passed discovery, a session-only soundcheck and a fresh Free Play request. The host transport spy recorded zero native HTTP requests. That verifies the protocol and isolation path. Actual model loading, native acceleration, resident memory, cold inference and musical quality need separate trials with approved weights. The local experiment covered a Mac host and Linux guest. Windows and other engine configurations need their own runtime evidence. The [CI workflow](../.github/workflows/local-workers.yml) separates platform checks from Linux container execution.

## Choosing a stronger boundary

| Option | When to consider it | What to verify |
| --- | --- | --- |
| [Colima](https://colima.run/docs/commands/) or [Docker Desktop](https://docs.docker.com/desktop/features/wsl/) | Local development on Mac or Windows | Inspect VM shares, agent forwarding, integration and guest identity. Ordinary containers on one engine can share a kernel. |
| [Rootless Docker](https://docs.docker.com/engine/security/rootless/tips/) | Dedicated Linux account | Confirm delegated controllers and the local socket owner. Check actual ceilings inside the guest. |
| [Firecracker](https://github.com/firecracker-microvm/firecracker/blob/main/docs/prod-host-setup.md) | A fresh guest kernel per job on a managed Linux KVM host | Maintain guest images, jailer, control socket, network devices and state reset. |
| [gVisor](https://gvisor.dev/docs/user_guide/compatibility/) | Mediate system calls through a user-space application kernel | Rehearse NumPy, Python wheels, cancellation and resource visibility before selecting it. |
| [Kata Containers](https://katacontainers.io/) | VM-backed isolation in a container scheduler | Check guest sharing, runtime selection and the storage path between guest and host. |
| [Apptainer](https://apptainer.org/docs/user/latest/bind_paths_and_mounts.html) | Research clusters with managed images | Inspect default home and working-directory binds, identity, networking and scheduler limits. |

These alternatives need their own adapters and evidence. The current broker trusts the selected local daemon, host, image provenance and operator. A source label detects stale code. A digest supplied by a service identifies what it claims to serve. Neither establishes provenance on a compromised machine. A dedicated disposable VM, independent image verification and external resource supervision are appropriate for hostile workloads. Even after a guest exits, the operator controls stored images and build caches.
