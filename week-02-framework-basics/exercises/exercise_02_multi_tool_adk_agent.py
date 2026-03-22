"""
Exercise 2: Multi-Tool ADK Agent
==================================
Difficulty: Beginner-Intermediate | Time: 2 hours

Task:
Build an ADK agent with 3 tools that can handle multi-step queries.
The agent should be able to chain tool calls to answer complex
questions like "Convert 100°F to Celsius, then round to nearest integer".

Instructions:
1. Complete the 3 tool functions: calculate, to_uppercase, convert_temperature
2. Create an LlmAgent with clear instructions mentioning each tool
3. Set up Runner and InMemorySessionService
4. Create the ask_agent helper function
5. Test with all 3 queries below
6. Bonus: Show session persistence across turns

Hints:
- ADK tools are plain functions — NO @tool decorator needed
- ADK reads your type hints and docstring — make them clear!
- For temperature conversion: C = (F - 32) * 5/9, F = C * 9/5 + 32
- Look at example_04_adk_tool_agent.py for the pattern

Requires: GOOGLE_API_KEY in your environment.

Run: python week-02-framework-basics/exercises/exercise_02_multi_tool_adk_agent.py
"""

import asyncio
import os
from dotenv import load_dotenv

load_dotenv("config/.env")
load_dotenv()

import logging
logging.getLogger("google_genai.types").setLevel(logging.ERROR)

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


# ── Step 1: Define tools as plain Python functions ──────────
# Remember: ADK tools need type hints AND docstrings.
# ADK uses these to generate the tool schema for the LLM.

def calculate(expression: str) -> str:
    """Evaluate a math expression and return the result.
    Supports: +, -, *, /, ** (power), parentheses.
    Examples: '25 * 4', '(100 - 32) * 5 / 9', '2 ** 8'
    """
    # TODO: Implement safe math evaluation
    # 1. Validate that expression only contains safe characters (digits, operators, spaces, parens, dots)
    # 2. Use eval() to compute the result
    # 3. Return a string like "25 * 4 = 100"
    # 4. Handle errors (return error message, don't crash!)
    # IMPORTANT: If an error is returned, do NOT retry.
    safe_chars = set("0123456789+-*/.() **")
    if not all(c in safe_chars for c in expression):
        return f"Error: Expression contains invalid characters: {expression!r}. Do NOT retry."
    try:
        result = eval(expression)  # noqa: S307 — safe chars validated above
        return f"{expression} = {result}"
    except Exception as e:
        return f"Error evaluating '{expression}': {e}. This is a terminal error."


def to_uppercase(text: str) -> str:
    """Convert text to uppercase.
    Use this when the user asks to capitalize or uppercase text.
    """
    # TODO: Convert text to uppercase and return it
    return text.upper()


def convert_temperature(value: float, from_unit: str, to_unit: str) -> str:
    """Convert temperature between Celsius and Fahrenheit.
    from_unit and to_unit should be 'celsius' or 'fahrenheit'.

    Formulas:
    - Celsius to Fahrenheit: F = C * 9/5 + 32
    - Fahrenheit to Celsius: C = (F - 32) * 5/9
    """
    # TODO: Implement temperature conversion
    # 1. Normalize from_unit and to_unit to lowercase
    # 2. If from_unit == to_unit, return the value as-is
    # 3. Convert between celsius and fahrenheit
    # 4. Return a string like "100°F = 37.78°C"
    # 5. Handle invalid units (return error message)
    f = from_unit.lower().strip()
    t = to_unit.lower().strip()

    valid = {"celsius", "fahrenheit"}
    if f not in valid or t not in valid:
        return f"Error: units must be 'celsius' or 'fahrenheit', got '{from_unit}' and '{to_unit}'"

    if f == t:
        return f"{value}°{f[0].upper()} = {value}°{t[0].upper()} (no conversion needed)"

    if f == "fahrenheit" and t == "celsius":
        result = (value - 32) * 5 / 9
        return f"{value}°F = {result:.2f}°C"
    else:  # celsius → fahrenheit
        result = value * 9 / 5 + 32
        return f"{value}°C = {result:.2f}°F"


# ── Step 2: Create the ADK agent ───────────────────────────
# TODO: Create an LlmAgent with:
#   - name: "multi_tool_agent"
#   - model: from GOOGLE_MODEL env var (default "gemini-2.5-flash")
#   - instruction: Tell the agent about each tool and when to use it
#   - tools: list of your 3 tool functions

# agent = LlmAgent(
#     name="multi_tool_agent",
#     model=...,
#     instruction=...,
#     tools=[...],
# )
agent = LlmAgent(
    name="multi_tool_agent",
    model=os.getenv("GOOGLE_MODEL", "gemini-2.5-flash"),
    instruction="""You are a helpful assistant with access to three tools:

1. **calculate(expression)** — Evaluates math expressions like '25 * 4' or '(100 - 32) * 5 / 9'.
   Use this for any arithmetic or mathematical computation.

2. **to_uppercase(text)** — Converts any text to uppercase.
   Use this when the user asks to capitalize or uppercase something.

3. **convert_temperature(value, from_unit, to_unit)** — Converts between Celsius and Fahrenheit.
   from_unit and to_unit must be 'celsius' or 'fahrenheit'.

For multi-step queries, chain tools as needed. Always use tools rather than computing mentally.
Be concise in your final answer — include the result and a brief explanation.""",
    tools=[calculate, to_uppercase, convert_temperature],
)


# ── Step 3: Set up Runner and SessionService ────────────────
# TODO: Create InMemorySessionService and Runner

# session_service = InMemorySessionService()
# runner = Runner(
#     agent=...,
#     app_name="multi_tool_app",
#     session_service=session_service,
# )
session_service = InMemorySessionService()
runner = Runner(
    agent=agent,
    app_name="multi_tool_app",
    session_service=session_service,
)


# ── Step 4: Create the ask_agent helper ─────────────────────
# TODO: Implement this async function that sends a query and returns the response

async def ask_agent(runner, session_service, session_id: str, query: str) -> str:
    """Send a query to the ADK agent and return the response.

    Args:
        runner: The ADK Runner instance
        session_service: The session service
        session_id: The session ID (for multi-turn conversations)
        query: The user's question

    Returns:
        The agent's response as a string
    """
    # TODO: Implement this function
    # 1. Call runner.run_async() with the query
    # 2. Iterate over events with async for
    # 3. Return the text from the final response event
    response_text = ""
    iterations = 0
    max_iterations = 10  # Safety valve for ADK agent loops

    async for event in runner.run_async(
        user_id="student",
        session_id=session_id,
        new_message=types.Content(
            role="user",
            parts=[types.Part(text=query)],
        ),
    ):
        if event.get_function_calls():
            iterations += 1
            if iterations > max_iterations:
                return "Error: Agent reached maximum tool iteration limit (10). Possible infinite loop detected."

        if event.is_final_response() and event.content and event.content.parts:
            response_text = event.content.parts[0].text
    return response_text


# ── Test your implementation ────────────────────────────────

async def run_tests():
    """Run test queries against the agent."""
    # TODO: Uncomment after implementing

    session = await session_service.create_session(
        app_name="multi_tool_app", user_id="student"
    )

    # Test 1: Simple calculation
    print("Test 1: Calculate 25 * 4")
    result = await ask_agent(runner, session_service, session.id, "Calculate 25 * 4")
    print(f"Agent: {result}")

    # Test 2: Temperature conversion
    print("\nTest 2: Convert 212 degrees Fahrenheit to Celsius")
    result = await ask_agent(runner, session_service, session.id,
        "Convert 212 degrees Fahrenheit to Celsius")
    print(f"Agent: {result}")

    # Test 3: Multi-step query (chains multiple tools)
    print("\nTest 3: Calculate 15 + 27, then convert that from Celsius to Fahrenheit")
    result = await ask_agent(runner, session_service, session.id,
        "Calculate 15 + 27, then convert that result from Celsius to Fahrenheit")
    print(f"Agent: {result}")

    # Bonus Test: Uppercase
    print("\nBonus: Convert 'hello world' to uppercase")
    result = await ask_agent(runner, session_service, session.id,
        "Convert 'hello world' to uppercase")
    print(f"Agent: {result}")


if __name__ == "__main__":
    print("Exercise 2: Multi-Tool ADK Agent")
    print("=" * 50)
    asyncio.run(run_tests())
    print("\n" + "=" * 50)
    print("All tests complete!")
