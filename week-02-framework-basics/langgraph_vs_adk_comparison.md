# LangGraph vs. Google ADK: Architectural Comparison

This document provides a detailed comparison between **LangGraph (LangChain)** and **Google ADK (Agent Development Kit)** for building agentic workflows.

## 1. Core Philosophy

| Feature | LangGraph (LangChain) | Google ADK |
| :--- | :--- | :--- |
| **Primary Abstraction** | **State Machine / Directed Graph**. You define nodes (functions) and edges (transitions) to control flow. | **Hierarchical Agents / Tools**. You define agents with high-level instructions and tools; the framework manages the loop. |
| **Control Flow** | **Explicit**. You have fine-grained control over every step of the agent's reasoning loop via the graph topology. | **Implicit / Orchestrated**. The `Runner` handles the "Think-Act-Observe" loop internally based on agent instructions and tool definitions. |
| **State Management** | **Graph State**. A shared dictionary/schema that nodes read from and write to. Includes "Checkpointers" for persistent state. | **Session Service**. State is managed per-session, including conversation history, artifacts, and context, handled by services like `InMemorySessionService` or persistent DBs. |

## 2. Tool Definition & Execution

| Feature | LangGraph | Google ADK |
| :--- | :--- | :--- |
| **Definition** | Typically requires decorators (`@tool`) and structured schemas (e.g., Pydantic) for complex logic. | **POPO (Plain Old Python Objects)**. Any standard Python function can be a tool; ADK uses docstrings for model instructions. |
| **Calling Loop** | Requires a dedicated `ToolNode` and conditional edges to handle tool calls and returns. | **Built-in**. Agents are tool-aware; the `Runner` automatically executes tools when the model requests them. |

## 3. Model Integration & Custom Models

| Feature | LangGraph | Google ADK |
| :--- | :--- | :--- |
| **Abstraction** | `BaseChatModel`. Highly extensible via LangChain's massive ecosystem of integrations. | `BaseLlm`. Clean, focused abstraction. Built on Google GenAI SDK but supports LiteLLM and completely custom classes. |
| **Custom Models** | Inherit from `BaseChatModel` and implement `_generate`. | Inherit from `BaseLlm` and implement `generate_content_async` (AsyncGenerator). |
| **Multi-Provider** | Via LangChain standard interfaces. | Via **LiteLLM integration** (using model strings like `openai/gpt-4o`) or custom `BaseLlm` classes. |

## 4. Vendor Focus & Ecosystem

*   **LangGraph**: Vendor-agnostic, part of the broader LangChain ecosystem. Best for complex, non-linear workflows with custom branching logic.
*   **Google ADK**: Optimized for Google’s AI ecosystem (Gemini, Vertex AI) but flexible enough for multi-cloud strategies via LiteLLM. Best for "Agent-first" designs with strong hierarchical coordination.

## 5. Implementation Summary (Exercise 1 Context)

In Exercise 1, we saw:
1.  **LangGraph** requires setting up a `StateGraph`, adding nodes for the model and tools, and defining the flow with `add_conditional_edges`.
2.  **Google ADK** requires defining an `LlmAgent` with tools and running it through a `Runner` with a `SessionService`.

## Conclusion

Choose **LangGraph** if you need **absolute control** over the flow logic (e.g., custom loops, complex branching, or human-in-the-loop steps).
Choose **Google ADK** if you want a **cleaner, agent-centric** abstraction that handles the plumbing (tool loops, sessions, history) automatically, especially if you are favoring the Gemini ecosystem.
