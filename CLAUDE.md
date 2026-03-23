# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repo Is

A 9-week hands-on curriculum for AI agent development. Two frameworks are taught and maintained **in parallel**: **LangGraph** (OpenAI/Groq-backed) and **Google ADK** (Gemini-backed). Observability is via **Arize Phoenix**.

The primary ongoing project is `project-topic-research-agent/`, which evolves each week to incorporate that week's concepts.

## Environment Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config/.env.example config/.env
# Edit config/.env with API keys
```

API keys go in `config/.env`. Scripts load it via `load_dotenv("config/.env")`. VS Code can auto-load it with `"python.envFile": "${workspaceFolder}/config/.env"` in `.vscode/settings.json`.

**Required API keys:**
- `OPENAI_API_KEY` — for LangGraph examples using OpenAI
- `GOOGLE_API_KEY` — for ADK/Gemini examples
- `GROQ_API_KEY` — default LLM provider for LangGraph (`LLM_PROVIDER=groq`)

**Key env vars:**
- `LLM_PROVIDER` — `groq` (default) or `openai`
- `GROQ_MODEL` — default `llama-3.3-70b-versatile`
- `GOOGLE_MODEL` — default `gemini-2.5-flash`
- `OPENAI_MODEL` — default `gpt-4o-mini`
- `PHOENIX_PORT` — default `6006`

## Running Things

**Topic Research Agent (main project):**
```bash
cd project-topic-research-agent
python src/main.py --framework langgraph --topic "AI in healthcare"
python src/main.py --framework adk --topic "Climate change"
python src/main.py --framework langgraph --topic "AI agents" --no-trace
```

**Week examples (run from repo root):**
```bash
python week-02-framework-basics/examples/example_09_adk_sequential_agent.py
```

**Tests:**
```bash
cd project-topic-research-agent
python -m pytest tests/ -v
python -m pytest tests/ -v --tb=short  # CI style
```

**Lint:**
```bash
ruff check shared/ project-topic-research-agent/src/ --ignore E501
```

## Architecture

### Shared Layer (`shared/`)
Reusable across all weeks:
- `shared/schemas/base_schemas.py` — Pydantic models: `ResearchSummary`, `AgentResponse`, `AgentTrace`, `ToolCallRecord`
- `shared/utils/api_helpers.py` — common HTTP/API utilities
- `shared/prompts/system_prompts.py` — reusable system prompt templates

### Config (`config/`)
- `phoenix_config.py` — `setup_tracing()` initializes Phoenix and instruments LangChain/LangGraph. Import at the top of any script/notebook to enable tracing.

### Topic Research Agent (`project-topic-research-agent/src/`)
- `main.py` — CLI entry point; dispatches to LangGraph or ADK implementation
- `agents/langgraph_agent.py` — LangGraph `StateGraph` with `ResearchState` TypedDict; nodes: `research` → `format` → END
- `agents/adk_agent.py` — Google ADK async implementation (same interface)
- `tools/` — `search.py`, `weather.py`, `calculator.py` (LangChain-compatible tool functions)
- `middlewares/` — `logging_mw.py`, `safety_guard.py` (prompt injection detection), `cost_guard.py` (token budget enforcement)
- `schemas/research_schemas.py` — project-specific Pydantic output models

### Framework Patterns
**LangGraph:** Explicit `StateGraph` with typed state (`TypedDict`), nodes as functions, edges connecting nodes. Synchronous by default.

**ADK:** Declarative `LlmAgent` objects composed into `SequentialAgent`/other workflow agents. Uses `Runner` + `InMemorySessionService`. Async (`run_async`). Context passes through session automatically — no explicit state wiring.

### Tracing (Arize Phoenix)
Phoenix runs locally at `http://localhost:6006`. For LangGraph: instrument via `LangChainInstrumentor`. For ADK: instrument via `GoogleGenAIInstrumentor`. The `--no-trace` flag skips Phoenix startup for faster iteration.

## Branch Strategy

One branch per week: `git checkout -b week-X-<topic>`. CI runs on `main` and `week-*` branches.
