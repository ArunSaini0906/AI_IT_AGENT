# Mock IT Support Automation Agent

This project contains a Flask-based mock IT admin panel and a Python automation agent that executes natural-language IT support requests through real browser interaction.

## Project structure

```text
backend/   Flask mock admin panel backed by SQLite
agent/     Browser controller, executor, logging, and CLI orchestration
llm/       Natural-language parsing and planning logic
agent.py   Root CLI entrypoint
```

## Features

- Hardcoded admin login with `admin / admin`
- SQLite database with `users` and `licenses` tables
- UI workflows for:
  - creating users
  - resetting passwords
  - assigning licenses
- Planner/executor split:
  - planner parses natural language into structured actions
  - executor performs the UI steps in Playwright
- Role- and label-based automation instead of brittle CSS selectors
- Multi-step logic for requests such as "create user and assign license"
- Execution logging, JSON trace output, and screenshots after every step
- Optional OpenAI parsing with rule-based fallback
- Retry logic for flaky browser interactions
- Headless toggle for CI or local demos

## Install

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## Run the backend

```bash
python -m backend
```

The app will start at `http://127.0.0.1:5000`.

## Run the agent

```bash
python agent.py "create user john@company.com"
python agent.py "reset password for john@company.com"
python agent.py "assign enterprise license to john@company.com"
python agent.py "create user john@company.com and assign pro license"
```

If the license type is omitted, the parser defaults to `basic`.

## Optional OpenAI parsing

Set `OPENAI_API_KEY` to enable LLM-based parsing. Without it, the project uses the built-in rule-based parser.

You can also override the model:

```bash
set OPENAI_MODEL=gpt-4o-mini
```

## Artifacts

Each agent run creates a timestamped folder inside `artifacts/` containing:

- `agent.log`
- `plan.json`
- `execution_trace.json`
- `screenshots/`
