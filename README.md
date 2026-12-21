# Terminal Workbench

Terminal Workbench is an interactive terminal dashboard for running commands, queuing follow-up jobs, and monitoring live output. It includes a color-coded prompt, a file explorer, command history, live widgets, and persistent Python and Node.js sessions.

## Quick start

### Python

Requires Python 3.10+ and an interactive terminal. From the repository root, run the commands for your platform.

**macOS, Linux, and other Unix-like systems**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install 'prompt-toolkit>=3,<4' psutil
.venv/bin/python terminal_workbench.py
```

**Windows PowerShell or Command Prompt**

```text
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install "prompt-toolkit>=3,<4" psutil
.venv\Scripts\python.exe terminal_workbench.py
```

### Rust

Requires Rust 1.70+ and Cargo. The Rust port has no third-party crate dependencies.

```sh
cd terminal-workbench-rust
cargo build --offline
./target/debug/terminal-workbench
```

On Windows, run `.\target\debug\terminal-workbench.exe` from the same directory. To run the included tests, use `cargo test --offline`.

## Queue commands

While a dashboard command is running, submit one of these at the Workbench prompt.

| Command | When it runs |
| --- | --- |
| `:queue always -- COMMAND` | After the previous command exits, regardless of status |
| `:queue success -- COMMAND` | After exit status 0 |
| `:queue failure -- COMMAND` | After a nonzero exit status |
| `:queue success -- COMMAND --else FALLBACK` | Runs `COMMAND` on success or `FALLBACK` on failure |

For example, enter `sleep 10` in a POSIX-style shell. While it runs, enter `:queue success -- echo Finished --else echo Interrupted`. Pressing **Ctrl+C** during `sleep` triggers the fallback.

Entries run in submission order and use the shell and working directory selected when queued. Each condition checks the last command that actually ran. Use `:queue list` to see waiting entries and `:queue clear` to discard them. **Exit** lets you keep working, quit immediately, wait for the current command and discard the queue, or finish the queue before quitting.

## Everyday workflow

| Action | Shortcut or command |
| --- | --- |
| Browse help and actions | **F1** or `:help` for help, **F7** for actions |
| Complete or recall a command | **Tab** for local completion, **F8** to search history |
| Switch shells or open a native shell | **F9** or `:shell` to switch, **F12** or `:tty` to open |
| Run a terminal editor or full-screen program | `:tty COMMAND` |
| Browse files and live widgets | **F2** for files, **F3** for widgets |
| Search output | **F10** |
| Insert Unicode characters or emoji | **F11** for characters, **Ctrl+G** for emoji |
| Use a persistent interpreter | `py` or `node`, then `:back` to return |

The prompt shows the user, host, current folder, and selected shell. Set an explicit shell with `--shell NAME_OR_PATH`. Workbench otherwise checks `TERMINAL_WORKBENCH_SHELL`, your saved shell choice, and `$SHELL` before falling back to an installed platform shell.

### Optional AI completion

Set `TERMINAL_AI_URL` to an OpenAI-compatible base URL ending in `/v1` and set `TERMINAL_AI_MODEL`. Set `TERMINAL_AI_KEY` if the endpoint requires it. The Rust port also needs `curl` for this feature.

**F4** sends the draft command and shell/OS context to the configured endpoint. Choosing a suggestion inserts it into the prompt for review.

## Documentation

- [Python quickstart and full shortcut reference](terminal_workbench_quickstart.md)
- [Rust build instructions and feature reference](terminal-workbench-rust/README.md)
