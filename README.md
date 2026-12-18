# AI QA & Review Agent

A CLI tool built with **Python** and the **Google Gemini API (`google-genai`)** that writes `pytest` unit tests (and fixes them if they fail) or performs a read-only Code Review.

Implemented directly with the official SDK without high-level agent frameworks to keep full control over tool execution, step limits, error handling, and file-system boundaries.

---

## Features

- **Two CLI Modes (`--mode`)**
  - `test` *(default)*: Reads a Python file, writes parametrized `pytest` unit tests (`@pytest.mark.parametrize`, `pytest.raises`), runs them, and fixes failing assertions until tests pass.
  - `review`: Reviews the target file for bugs, edge cases, security issues, and code style in **read-only mode** (only `list_project_files` and `read_code_file` are available to the model).
- **File Export (`--output`)**
  - Optional `-o / --output` flag saves the final Markdown report to a file.
- **External Project Support (`--repo`)**
  - Can analyze any local Python repository, inspect its file structure (`list_project_files`), auto-detect its `venv` / `.venv`, and run `pytest` inside that project's directory.
- **Explicit ReAct Loop**
  - Automatic function calling is disabled (`AutomaticFunctionCallingConfig(disable=True)`), so every tool call is logged to the console and limited by `--max-steps`.
- **Safety & Error Handling**
  - **Directory boundary check:** File paths are normalized with `Path.resolve()` and verified with `Path.is_relative_to(TARGET_REPO)` to block Path Traversal outside the target project folder.
  - **Isolated test runs:** Runs pytest via the target project's venv (or sys.executable fallback) with -m pytest and a 30s default timeout.
  - **API retry & clean CLI errors:** Retries transient `429` / `503` errors with increasing delays (`5s * attempt`) and raises a custom `AgentAPIError` (`raise ... from e`) so the CLI exits cleanly without a raw traceback.

---

## Project Structure

```text
AI-QA-Review-Agent/
├── core/
│   ├── agent.py          # ReAct loop, tool execution, retry logic, AgentAPIError
│   ├── prompts.py        # System prompts for test and review modes
│   └── tools.py          # File read/write tools and pytest runner
├── sample_app/
│   └── discount.py       # Sample module with validation and discount logic
├── tests/
│   └── test_discount.py  # Generated tests
├── main.py               # CLI entry point (argparse)
├── .env.example          # Environment variable template
├── .gitignore
└── requirements.txt
```

---

## Setup

### 1. Clone the repository
```bash
git clone https://github.com/Tar8117/AI-QA-Review-Agent.git
cd AI-QA-Review-Agent
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**Windows (Git Bash):**
```bash
python -m venv venv
source venv/Scripts/activate
```

**Linux / macOS:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Add your API key
Create a `.env` file in the project root (see `.env.example`):
You can get a free Gemini API key (no credit card required) in [Google AI Studio](https://aistudio.google.com/apikey).

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

---

## Usage

### Generate and run unit tests (`test` is the default mode)
```bash
python main.py -t sample_app/discount.py -m test
```
or
```bash
python main.py -t sample_app/discount.py
```

### Run a read-only Code Review
```bash
python main.py -t core/tools.py -m review
```

### Save a review report to a file
```bash
python main.py -t core/agent.py -m review -o reviews/agent_review.md --max-steps 5
```

### Analyze an external repository
```bash
python main.py --repo "D:\Dev\pizza-store" -t src/api/pizzaservice_api.py -m review
```

### Show all CLI options
```bash
python main.py --help
```
> **Note on `--max-steps`:** Limits loop iterations to avoid infinite loops and control API token usage. `review` mode usually finishes in 2-4 steps (`5` is plenty), while `test` mode needs more iterations if tests require fixes (keep `10` or higher). Because `test` mode only edits test files (never your source code), hitting the step limit may indicate a bug in the target file. In that case, run `--mode review` to inspect it.

| Flag | Short | Default | Description |
|---|---|---|---|
| `--target` | `-t` | *(required)* | Relative path to the target file |
| `--mode` | `-m` | `test` | Agent mode: `test` or `review` |
| `--max-steps` | -- | `10` | Maximum number of loop steps |
| `--output` | `-o` | `None` | File path to save the final report |
| `--repo` | `-r` | `None` | Path to an external project directory (defaults to the agent folder) |

---

## Example Output (`test` mode)

When run on `sample_app/discount.py`, the agent reads the code, writes tests, catches a calculation mistake on the first `pytest` run, fixes the test file, and re-runs until all 13 tests pass:

```text
[AGENT] Режим: TEST | Цель: sample_app/discount.py
[STEP 1] LLM вызывает инструмент: read_code_file({'relative_path': 'sample_app/discount.py'})
[STEP 1] Результат read_code_file: {'content': 'def calculate_final_price...', 'error': None}...
[STEP 2] LLM вызывает инструмент: write_code_file({'relative_path': 'tests/test_discount.py', ...})
[STEP 2] Результат write_code_file: {'success': True, 'error': None}...
[STEP 3] LLM вызывает инструмент: run_tests({'test_target': 'tests/test_discount.py'})
[STEP 3] Результат run_tests: {'passed': False, 'exit_code': 1, 'output': '... AssertionError ...'}...
[STEP 4] LLM вызывает инструмент: write_code_file({'relative_path': 'tests/test_discount.py', ...})
[STEP 4] Результат write_code_file: {'success': True, 'error': None}...
[STEP 5] LLM вызывает инструмент: run_tests({'test_target': 'tests/test_discount.py'})
[STEP 5] Результат run_tests: {'passed': True, 'exit_code': 0, 'output': '... 13 passed in 0.02s ...'}...

[AGENT] Работа завершена (TEST)! Финальный отчёт: ...
```

---

## Tech Stack

- Python 3.12
- Google GenAI SDK (`google-genai`, `gemini-3.5-flash-lite`)
- `pytest`
- `python-dotenv`

