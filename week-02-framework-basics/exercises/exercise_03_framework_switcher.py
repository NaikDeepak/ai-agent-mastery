"""
Exercise 3: Framework Switcher
================================
Difficulty: Intermediate | Time: 2.5 hours

Task:
Build an agent system where the SAME tools and SAME query can run
on either LangGraph or ADK, switchable via a parameter. Then compare
the outputs from both frameworks.

This teaches you to think about tools as framework-agnostic logic.

Instructions:
1. Complete the shared tool functions (plain Python — no decorators)
2. Implement build_langgraph_agent() that wraps tools for LangGraph
3. Implement build_adk_agent() that uses tools with ADK
4. Implement run_with_framework() that dispatches to the right framework
5. Implement compare_frameworks() that runs both and prints results
6. Test with the queries below

Hints:
- Write tool logic ONCE as plain functions
- For LangGraph: use @tool decorator when wrapping
- For ADK: pass plain functions directly
- Use time.time() to measure execution time
- Look at example_05_framework_comparison.py for the pattern

Run: python week-02-framework-basics/exercises/exercise_03_framework_switcher.py
"""

import asyncio
import os
import time
from dotenv import load_dotenv

load_dotenv("config/.env")
load_dotenv()

import logging
logging.getLogger("google_genai.types").setLevel(logging.ERROR)


# ══════════════════════════════════════════════════════════════
# Step 1: Shared tool logic (framework-agnostic)
# ══════════════════════════════════════════════════════════════
# Write the core logic here. These functions will be wrapped
# differently for each framework.

def calculate_logic(expression: str) -> str:
    """Evaluate a math expression safely.

    Args:
        expression: A math expression like '15 * 7' or '2 ** 10'

    Returns:
        A string with the result, e.g., '15 * 7 = 105'
    """
    # TODO: Implement safe math evaluation
    # 1. Validate that only safe characters are used (digits, operators, spaces, dots, parens)
    # 2. Use eval() to compute
    # 3. Return formatted result string
    # 4. Handle errors gracefully (return error message)
    safe_chars = set("0123456789+-*/.() **")
    if not all(c in safe_chars for c in expression):
        return f"Error: Invalid characters in expression: {expression!r}"
    try:
        result = eval(expression)  # noqa: S307
        return f"{expression} = {result}"
    except Exception as e:
        return f"Error: {e}"


def reverse_text_logic(text: str) -> str:
    """Reverse a string.

    Args:
        text: The text to reverse

    Returns:
        The reversed text
    """
    # TODO: Implement string reversal
    return text[::-1]


# ══════════════════════════════════════════════════════════════
# Step 2: Build LangGraph agent
# ══════════════════════════════════════════════════════════════

def build_langgraph_agent():
    """Build a LangGraph agent using the shared tools.

    Returns:
        A compiled LangGraph app ready to invoke.
    """
    from langchain_core.tools import tool
    from langchain_core.messages import HumanMessage
    from langgraph.graph import StateGraph, END
    from langgraph.prebuilt import ToolNode
    from typing import TypedDict, Annotated
    from langgraph.graph import add_messages

    # TODO: Wrap shared functions with @tool decorator
    # @tool
    # def calculate(expression: str) -> str:
    #     """Evaluate a math expression. Example: '15 * 7'"""
    #     return calculate_logic(expression)
    #
    # @tool
    # def reverse_text(text: str) -> str:
    #     """Reverse a string."""
    #     return reverse_text_logic(text)
    @tool
    def calculate(expression: str) -> str:
        """Evaluate a math expression. Example: '15 * 7'"""
        return calculate_logic(expression)

    @tool
    def reverse_text(text: str) -> str:
        """Reverse a string. Example: reverse_text('hello') returns 'olleh'"""
        return reverse_text_logic(text)

    lg_tools = [calculate, reverse_text]

    # TODO: Set up LLM with provider flexibility (groq/openai)
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "groq":
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))
    else:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))

    # TODO: Bind tools to LLM
    llm_with_tools = llm.bind_tools(lg_tools)

    # TODO: Define AgentState (TypedDict with messages)
    class AgentState(TypedDict):
        messages: Annotated[list, add_messages]

    # TODO: Define agent_node and should_continue functions
    def agent_node(state: AgentState) -> AgentState:
        for attempt in range(3):
            try:
                return {"messages": [llm_with_tools.invoke(state["messages"])]}
            except Exception:
                if attempt == 2:
                    raise

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return "end"

    # TODO: Build StateGraph with agent → tools → agent loop
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(lg_tools))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    graph.add_edge("tools", "agent")

    # TODO: Return compiled graph
    return graph.compile()


# ══════════════════════════════════════════════════════════════
# Step 3: Build ADK agent
# ══════════════════════════════════════════════════════════════

def build_adk_agent():
    """Build an ADK agent using the shared tools.

    Returns:
        Tuple of (runner, session_service)
    """
    from google.adk.agents import LlmAgent
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService

    # TODO: Create ADK-compatible tool functions
    # These can call the shared logic directly:
    # def calculate(expression: str) -> str:
    #     """Evaluate a math expression. Example: '15 * 7'"""
    #     return calculate_logic(expression)
    #
    # def reverse_text(text: str) -> str:
    #     """Reverse a string."""
    #     return reverse_text_logic(text)
    def calculate(expression: str) -> str:
        """Evaluate a math expression. Example: '15 * 7' returns '15 * 7 = 105'"""
        return calculate_logic(expression)

    def reverse_text(text: str) -> str:
        """Reverse a string. Example: reverse_text('hello') returns 'olleh'"""
        return reverse_text_logic(text)

    # TODO: Create LlmAgent with tools
    agent = LlmAgent(
        name="switcher_adk_agent",
        model=os.getenv("GOOGLE_MODEL", "gemini-2.5-flash"),
        instruction="""You are a helpful assistant with two tools:
1. **calculate(expression)** — evaluates math expressions like '15 * 7' or '2 ** 10'.
2. **reverse_text(text)** — reverses a string character by character.

For multi-step queries, chain tools as needed. Use tools instead of computing mentally.
Be concise.""",
        tools=[calculate, reverse_text],
    )

    # TODO: Create InMemorySessionService and Runner
    session_service = InMemorySessionService()
    runner = Runner(
        agent=agent,
        app_name="switcher_app",
        session_service=session_service,
    )

    # TODO: Return (runner, session_service)
    return runner, session_service


# ══════════════════════════════════════════════════════════════
# Step 4: Run with either framework
# ══════════════════════════════════════════════════════════════

def run_with_framework(framework: str, query: str) -> dict:
    """Run a query using the specified framework.

    Args:
        framework: "langgraph" or "adk"
        query: The user's question

    Returns:
        Dict with keys: "result" (str), "time_seconds" (float), "framework" (str)
    """
    # TODO: Handle errors — return error message in result dict
    start = time.time()
    try:
        if framework == "langgraph":
            from langchain_core.messages import HumanMessage
            app = build_langgraph_agent()
            # Added recursion_limit for safety
            output = app.invoke(
                {"messages": [HumanMessage(content=query)]},
                config={"recursion_limit": 10}
            )
            result = output["messages"][-1].content

        elif framework == "adk":
            from google.genai import types

            async def _run():
                runner, session_service = build_adk_agent()
                session = await session_service.create_session(
                    app_name="switcher_app", user_id="user1"
                )
                response_text = ""
                iterations = 0
                max_iterations = 10 # Safety valve

                async for event in runner.run_async(
                    user_id="user1",
                    session_id=session.id,
                    new_message=types.Content(
                        role="user", parts=[types.Part(text=query)]
                    ),
                ):
                    if event.get_function_calls():
                        iterations += 1
                        if iterations > max_iterations:
                            return "Error: Agent reached maximum tool iteration limit (10)."
                    if event.is_final_response() and event.content and event.content.parts:
                        response_text = event.content.parts[0].text
                return response_text

            result = asyncio.run(_run())

        else:
            result = f"Unknown framework: {framework}"

    except Exception as e:
        result = f"Error: {type(e).__name__}: {e}"

    elapsed = time.time() - start
    return {"framework": framework, "result": result, "time_seconds": round(elapsed, 2)}



# ══════════════════════════════════════════════════════════════
# Step 5: Compare both frameworks
# ══════════════════════════════════════════════════════════════

def compare_frameworks(query: str):
    """Run the same query on both frameworks and print comparison.

    Args:
        query: The question to ask both frameworks
    """
    # TODO: Implement comparison
    # 1. Run with LangGraph: run_with_framework("langgraph", query)
    # 2. Run with ADK: run_with_framework("adk", query)
    # 3. Print both results side by side
    # 4. Print execution times
    # 5. Note any differences in the answers
    print(f"\n  Query: {query!r}")
    print("  " + "-" * 54)

    lg_out = run_with_framework("langgraph", query)
    adk_out = run_with_framework("adk", query)

    print(f"  [LangGraph]  ({lg_out['time_seconds']}s)")
    print(f"  {lg_out['result']}")
    print(f"\n  [ADK]        ({adk_out['time_seconds']}s)")
    print(f"  {adk_out['result']}")

    diff = abs(lg_out["time_seconds"] - adk_out["time_seconds"])
    faster = "LangGraph" if lg_out["time_seconds"] < adk_out["time_seconds"] else "ADK"
    print(f"\n  ⏱  {faster} was faster by {diff:.2f}s")


# ══════════════════════════════════════════════════════════════
# Test your implementation
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("Exercise 3: Framework Switcher")
    print("=" * 50)
    print("Running the same query through LangGraph AND ADK...\n")

    # Test 1: Simple calculation
    print("\nTest 1: What is 15 * 7?")
    compare_frameworks("What is 15 * 7?")

    # Test 2: String operation
    print("\nTest 2: Reverse the word 'framework'")
    compare_frameworks("Reverse the word 'framework'")

    # Test 3: Multi-step (requires chaining)
    print("\nTest 3: Calculate 2 ** 10 and then reverse that number")
    compare_frameworks("Calculate 2 to the power of 10, then reverse that number as a string")

    print("\n" + "=" * 50)
    print("All tests complete!")
