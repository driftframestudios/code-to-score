# Set up Code to Score on Mac, Windows or Linux

Install Git and uv for [Mac](#mac), [Windows](#windows) or [Linux](#linux), then run the studio from a checkout. Python builds the players and the browser runs the examples. The first run can download Python 3.12 and the [locked dependencies](../uv.lock).

## Start with recorded examples

```sh
git clone https://github.com/driftframestudios/code-to-score.git
cd code-to-score
uv run --locked --extra local python -m score.live --no-browser --recorded-only
```

In an existing checkout, run just the last line from the repository root. Open the address printed in the terminal. Choose **AI Lab** for recorded replays or **Signal Rack** to inspect a Python rule. If the port is busy, use the alternate port suggested in the terminal and open the new address. Press Ctrl+C to stop the local server.

## Play with local AI

Use the [Qwen quickstart](local-models.md#start-with-the-qwen-reference) to install Ollama, choose a local model and make a checked reply. For LM Studio, llama.cpp, MLX LM or vLLM, start your [supported runner](local-models.md#start-a-runner-you-trust) and use the same picker in Free Play.

## Fix local startup

| What you see | What to try |
| --- | --- |
| Git or uv is missing | Follow the installation steps for [Mac](#mac), [Windows](#windows) or [Linux](#linux). Open a fresh terminal and run `git --version` and `uv --version`. |
| Python or a package needs attention | Start in the directory with `pyproject.toml` and `uv.lock`. Check `uv run --locked python --version` for Python 3.12. Use the `local` extra to start the web studio, `evals` for the recorded evaluation, or `mcp` to start the local tools. Run the chosen command with network access to prepare the cache, then add `--offline` after `uv run` for cached runs. |
| Search asks for SQLite FTS5 | [Check the Python interpreter and run a sample search](#check-the-interpreter-and-search). |
| The browser stays closed or the address returns 403 | Open the exact address printed in the terminal on the machine where the studio is running. Use `127.0.0.1` and the printed port. |
| The terminal says a port is in use | Rerun the startup command with the alternate `--port` value it suggests and open the new printed address. |
| The terminal stops before showing an address | Read the build error in that terminal. Check the selected Python environment, free disk space and write access for the temporary build. Run the startup command from the complete checkout. |
| `/diagnostics` returns 404 in recorded mode | Check playback in Free Play or AI Lab. The live model routes, including this report, are off in recorded mode. |
| A portable player opens with missing sounds | Open the generated `index.html` with the sound folders beside it. Choose **Play** or **Resume** and check your audio output. [Work from a portable copy](delivery.md). |
| Startup asks you to check `models.json` | Stop your studio. Keep a backup of the preferences file before moving it aside, then restart. The studio uses the default selection until you save a new soundcheck. [Restore the model selection](local-models.md#reopen-or-reset). |
| The studio opens and the model needs attention | Choose **Quick mix** or **AI Lab** while you [check the runner and model](local-models.md#resolve-a-model-setup-problem). |

To see which stage stopped, rerun the same startup command with `--diagnostic-log`. Diagnostic lines appear on stderr. For support, share the stage and outcome you observed. Keep raw build output and machine details local. [Read the diagnostic stages](../score/diagnostics.md#read-the-terminal-diagnostics).

The Python studio uses Git, uv and its Python packages. Use the separate [Node setup](development.md#choose-node-for-the-developer-tools) for browser tests, studies and Node hosting.

## Mac

Check [Apple menu → About This Mac](https://support.apple.com/en-us/116943). Open Terminal and run `uname -m`.

| Mac | Expected result | Setup |
| --- | --- | --- |
| Apple silicon, listed under **Chip** | `arm64` | Use a native Terminal. If you see `x86_64`, [check for Rosetta](https://support.apple.com/en-us/102527) and reopen Terminal natively before installing tools. |
| Intel, listed under **Processor** | `x86_64` | Use the Intel builds of uv and Python. The same songs and controls run on the CPU. |

Run `git --version`. For a fresh install, `xcode-select --install` includes [Git](https://git-scm.com/install/mac). Install [uv](https://docs.astral.sh/uv/getting-started/installation/) for your Mac. With Homebrew, run `brew install uv`. Reopen Terminal and check `uv --version`.

## Windows

Check your [processor](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-processor) in PowerShell with `Get-CimInstance Win32_Processor | Select-Object Name, Architecture`. Code 9 means x64 and 12 means Arm64. Choose matching builds when an installer asks.

Install [Git for Windows](https://git-scm.com/install/windows) and [uv](https://docs.astral.sh/uv/getting-started/installation/). With WinGet, run each line separately.

```powershell
winget install --id Git.Git -e --source winget
winget install --id astral-sh.uv -e
```

Open a fresh PowerShell window. Check `git --version` and `uv --version`. Set `$env:PYTHONUTF8 = '1'` in that window for [Python’s UTF-8 mode](https://docs.python.org/3.12/using/cmdline.html#envvar-PYTHONUTF8), especially when piping output with chord names such as F♯.

## Linux

Install Git with your distribution’s package manager and install [uv](https://docs.astral.sh/uv/getting-started/installation/). Check `git --version` and `uv --version`, then [start with a recorded example](#start-with-recorded-examples). Use the printed loopback address in a browser on the same computer. The [Ollama Linux guide](https://docs.ollama.com/linux) covers an optional native runner. A system service has its own settings and model store.

## Play Window Seat

Choose a writable local folder. In an existing checkout, run just the last line at its root. The first run can download Python 3.12 and the [locked dependencies](../uv.lock).

```sh
git clone https://github.com/driftframestudios/code-to-score.git
cd code-to-score
uv run --locked python -m score window-seat
```

Double-click **rehearsals/window-seat.html** and choose **Play from start**. The player includes its samples. You can close the terminal and play offline.

To rebuild offline, run `uv run --offline --locked python -m score window-seat`. If [uv’s cache](https://docs.astral.sh/uv/reference/cli/#uv-run--offline) lacks a dependency, run the original command online first.

## Check the interpreter and search

```sh
uv run --locked python -c "import platform, sysconfig; print(platform.python_version(), platform.machine(), sysconfig.get_platform())"
uv run --locked python -m score.search "offbeat answer"
```

Expect Python **3.12** and your architecture. On 64-bit Windows, look for `win-amd64` or `win-arm64`. A match for **window-89** confirms that [SQLite FTS5](https://www.sqlite.org/fts5.html) can search the score. If your Python lacks FTS5, [install a managed interpreter](https://docs.astral.sh/uv/guides/install-python/) with `uv python install 3.12`. In a fresh checkout, run `uv run --managed-python --locked python -m score.search "offbeat answer"` to create the environment with that interpreter. [ID and note searches](../score/search.md) work independently of FTS5.

## Save a take safely

- Give each take you want to keep a new name. Quote paths with spaces, for example `uv run --locked python -m score window-seat -o "rehearsals/first take.wav"`. The exporter replaces an existing destination. If Windows reports a sharing violation, close the player holding the file or use another name. [Windows reserves names](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file) such as `AUX` and `CON`, even with an extension.
- Save [editable scores](../scores/README.md) as UTF-8 without a byte order mark. Copy the example JSON and edit it directly. [Windows PowerShell 5.1](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_character_encoding) writes UTF-16LE with `>`. Use the studio’s output option for music files.

## Optional local arranger

Install Ollama for [Mac](https://docs.ollama.com/macos), [Windows](https://docs.ollama.com/windows) or [Linux](https://docs.ollama.com/linux). Check the vendor’s system requirements before choosing a model.

Use the running Ollama service if it already listens on loopback with cloud features disabled. To start a dedicated server, first close the background app that owns its port. Run the matching command in a separate terminal. The local-only setting applies to the process you start.

**macOS or Linux · Terminal**

```sh
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

**Windows · PowerShell**

```powershell
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_HOST = '127.0.0.1:11434'
ollama serve
```

Open a second terminal at the repository root. For local Ollama, clear an inherited `OLLAMA_API_KEY` in the shell where you will start the studio.

<a id="start-the-studio-with-a-local-ollama-shell"></a>

- **macOS or Linux · Terminal** — `unset OLLAMA_API_KEY`
- **Windows · PowerShell** — `Remove-Item Env:OLLAMA_API_KEY -ErrorAction SilentlyContinue`

For a Linux service managed by systemd, apply local-only settings to that service and restart it through the service manager. Shell settings apply to commands you start in that shell.

Follow the [Qwen quickstart](local-models.md#start-with-the-qwen-reference) to check the model and hear its first reply. Press Ctrl+C in the server terminal to stop the process you started.

On Apple silicon you can also run [MLX LM directly](local-models.md#start-a-runner-you-trust). The [MLX comparison](mlx.md) measures a specific checkpoint against the Ollama reference.

[Project map](../README.md) · [Developer guide](development.md)

## Do I need Docker or Colima?

Python builds the players and your browser schedules the audio. Recorded examples, local rules and trusted native runners work with the ordinary checkout. Use `--recorded-only` for playback without model requests. Use `--no-runner` to connect to a service you manage.

Choose the [optional worker setup](../runbooks/isolation.md#setup) to run phrase lookup, mix comparisons or Ollama with explicit file, network and resource limits. Each option applies to the command you run. The [measurements](../planning/local-isolation.md) cover the cost of starting a fresh worker.
