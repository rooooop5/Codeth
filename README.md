# Codeth

A small terminal-based coding agent that runs locally via [Ollama](https://ollama.com). Codeth operates inside a sandboxed working directory, inspects your codebase, and makes targeted edits through a structured set of tools — with a polished [Rich](https://github.com/Textualize/rich)-powered interface.

---

## Requirements

- Python 3.14+
- [Ollama](https://ollama.com) running locally or on a reachable host
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

---

## Installation

```bash
git clone <repo-url>
cd small-coding-agent
uv sync
```

---

## Usage

```bash
uv run codeth.py <working_directory> [--model MODEL] [--iterations N] [--verbose]
```

`working_directory` is the only required argument — it sets the directory Codeth is sandboxed to.

```bash
# Basic
uv run codeth.py my_project/

# With options
uv run codeth.py my_project/ --model llama3.1:70b --iterations 100 --verbose
```

If your Ollama instance is on a remote host:

```bash
# .env
OLLAMA_HOST=http://192.168.1.10:11434
```

---

## Dot Commands

Type these at the prompt at any time:

| Command | Description |
|---|---|
| `.bye` | Exit |
| `.clear` | Clear the terminal |
| `.verbose` | Toggle verbose mode on/off |
| `.messages` | Print the full message history |
| `.tokens` | Show total tokens used this session |
| `.model` | Show the current model |
| `.model=<name>` | Switch to a different Ollama model |
| `.iterations` | Show the current iteration limit |
| `.iterations=<n>` | Change the iteration limit |

---

## Tools

| Tool | Description | Approval Required |
|---|---|---|
| `get_file_content` | Read a file with offset and limit for large files | No |
| `list_files` | List files and directories at a path | No |
| `get_directory_tree` | Recursively map directory structure | No |
| `create_file` | Create a new file, optionally with initial content | No |
| `create_directory` | Create a new directory including parents | No |
| `replace_in_file` | Replace a unique block of text within a file | No |
| `overwrite_file` | Replace the entire contents of an existing file | Yes |
| `run_python_program` | Execute a Python file and return stdout/stderr | Yes |

Tools marked as approval required pause and show the arguments before executing, letting you confirm or deny each call.

---

## Configuration Defaults

Edit `config.py` to set defaults used when CLI arguments are omitted:

```python
WORKING_DIRECTORY = 'my_project/'
MODEL = 'gpt-oss:120b'
MAX_ITERATIONS = 50
```

---

## Project Structure

```
small-coding-agent/
├── codeth.py               # Entry point, argparse, wires everything together
├── agent.py                # Codeth class — loop, tool dispatch, dot commands, UI
├── config.py               # Default model, working directory, iteration cap
├── pyproject.toml
├── core/
│   ├── schemas.py          # ToolResult, Tool, message dataclasses, system prompt
│   └── sandbox_checks.py   # Composable sandbox validation helpers
└── tools/
    ├── __init__.py
    ├── read_file.py
    ├── list_files.py
    ├── write_file.py
    ├── create_file_dir.py
    └── run_python_files.py
```

---

## Internals

### Composable Sandbox

Instead of each tool reimplementing path validation, checks like `sandbox_check`, `filepath_exists_check`, and `is_file_check` are declared as a list and run in order via `handle_checks`. Adding a new check is one function and a string in a list.

### Structured Tool Results

Every tool returns the same shape — `status`, `code`, `error`, `detail`, and `tool_result`. The `detail` field is written as recovery guidance directed at the model, telling it not just what went wrong but what to do next. This meaningfully reduces retry loops.

### Approval Gate

Requiring confirmation before `overwrite_file` and `run_python_program` is inserted cleanly in the loop without tangling the rest of the flow. A denied approval returns a proper `ToolResult` so the model knows it was blocked and can respond accordingly.

### Randomised Tool Descriptions

Each tool has a `list[str]` of descriptions and a `display_description` property that picks one at random on each call. It makes the terminal feel alive rather than mechanical.

### Iteration Limit Handling

When the agent exhausts its iteration budget without producing a final response, Codeth makes one additional call asking the model to summarise what was accomplished and what remains. This prevents silent failures — there is always a final response.

### UI and Loop Are Not Separated Yet (v2)

`agent.py` currently does two jobs: running the agent (message history, model calls, tool dispatch) and rendering the UI (panels, input, formatting). The fix for a future version is a pure `Agent` class that yields structured events, with a separate rendering layer on top. The sandbox, `ToolResult` contract, and tool registry all stay exactly as they are — it's a clean refactor, not a rewrite.