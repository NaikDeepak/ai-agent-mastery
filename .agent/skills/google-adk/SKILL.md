---
name: google-adk
description: Instructions and reference for building agents using the Google Agent Development Kit (ADK).
---

# Google ADK Skill

This skill provides comprehensive guidance for developing, orchestrating, and deploying AI agents using the Google Agent Development Kit (ADK).

## 🚀 Model Standards (March 2026 Audit)

| Tier | Model ID | Use Case |
|------|----------|----------|
| **Standard (Flash)** | `gemini-2.5-flash` | Default for most agents. High speed, low cost. |
| **Efficient (Lite)** | `gemini-3.1-flash-lite-preview` | Ultra-low latency tasks. |
| **Advanced (Pro)** | `gemini-3.1-pro-preview` | Complex reasoning, multi-turn logic, and high-fidelity media analysis. |
| **Live** | `gemini-2.5-flash-live-001` | Real-time audio/video streaming interactions. |

> [!IMPORTANT]
> `gemini-2.0-flash` is retired as of June 1, 2026. Always use `gemini-2.5-flash` or newer.

## 🤖 Core API Patterns

### Defining a Simple Agent
```python
from google.adk.agents import LlmAgent
from google.adk.tools import google_search

agent = LlmAgent(
    name="research_agent",
    model="gemini-2.5-flash",
    instruction="Research the given topic and summarize findings.",
    tools=[google_search]
)
```

### Multi-Agent Orchestration
ADK uses a hierarchical approach where a parent agent coordinates sub-agents.

```python
from google.adk.agents import CoordinatorAgent

team = CoordinatorAgent(
    name="research_team",
    model="gemini-3.1-pro-preview",
    sub_agents=[search_agent, writer_agent],
    strategy="sequential" # or "parallel"
)
```

## 🛠️ Tool Integration
Agents can use `google_search`, custom Python functions, or OpenAPI specifications.
- **Custom Functions**: Ensure docstrings are descriptive as they act as the tool definition for the LLM.
- **Error Handling**: Use the `SharedState` context to pass error information between agents in a workflow.

## 📚 References
- [Official ADK Python Repo](https://github.com/google/adk-python)
- [llms.txt (README)](https://github.com/google/adk-python/blob/main/llms.txt)
- [llms-full.txt (Full Docs)](https://github.com/google/adk-python/blob/main/llms-full.txt)
