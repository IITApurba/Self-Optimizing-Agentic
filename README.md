# Autonomous Software Engineering Agent

A LangGraph-based autonomous SWE agent that turns GitHub issues into PRs using a plan -> code -> review workflow.

## What is implemented

- Issue intake from GitHub issue URLs or issue payloads.
- Dynamic model routing across Claude, Gemini, and GPT-4.1.
- Persistent execution memory in JSONL plus durable checkpoints in SQLite.
- Tool adapters for GitHub, filesystem, and terminal execution.
- A workflow runner that can use LangGraph when installed, or a deterministic sequential fallback when it is not.
- LangSmith-friendly tracing metadata helpers for structured runs.

## Layout

- `src/autonomous_swe_agent/` contains the agent runtime and workflow.
- `src/autonomous_swe_agent/tools/` contains the GitHub, filesystem, and terminal tool adapters.
- `tests/` contains lightweight core checks.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional extras:

```bash
pip install -e '.[workflow,llm]'
```

## Environment

Create a `.env` file or export the variables directly:

- `GITHUB_TOKEN`
- `GITHUB_REPOSITORY` such as `owner/repo`
- `GITHUB_BASE_BRANCH` such as `main`
- `AUTONOMOUS_AGENT_STATE_DIR` for checkpoints and memory
- `LANGSMITH_API_KEY` if tracing is enabled in your LangChain stack
- `LANGSMITH_PROJECT` for trace grouping
- `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and/or `GOOGLE_API_KEY` when you want live model calls

## CLI

Run a local dry-run against a GitHub issue or an issue payload file:

```bash
asae issue --repo owner/repo --number 123
asae issue --issue-file examples/issue.json
```

You can also run the workflow against local context:

```bash
asae demo --repo owner/repo --issue-title "Fix flaky parser" --issue-body "Parser fails on empty input"
```

## Notes

The project is scaffolded to be production-ready in structure, but provider credentials and repository access are still required for end-to-end PR creation.
