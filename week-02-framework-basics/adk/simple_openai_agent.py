"""
ADK OpenAI Agent Example
=========================
A complete implementation of a Google ADK tool-using agent that uses 
OpenAI as the LLM provider instead of Gemini.

Features:
  - Weather lookup (Open-Meteo API)
  - Calculator (safe math evaluation)
  - Automatic tool-calling loop (handled by ADK via LiteLLM)
  - Session persistence across conversation turns

Requires: 
  - OPENAI_API_KEY in your environment.
  - LiteLLM installed: pip install litellm

Run: python week-02-framework-basics/adk/simple_openai_agent.py
"""

import asyncio
import logging
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv("config/.env")
load_dotenv()

# ADK and GenAI imports
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Suppress noisy logs
logging.getLogger("google_genai.types").setLevel(logging.ERROR)

# ═══════════════════════════════════════════════════════════════
# TOOLS
# ═══════════════════════════════════════════════════════════════

def get_weather(city: str) -> str:
    """Get the current weather for a city.
    Returns temperature and wind speed.
    Use this when the user asks about weather conditions.
    """
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10,
        ).json()

        if geo.get("results"):
            loc = geo["results"][0]
            weather = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": loc["latitude"],
                    "longitude": loc["longitude"],
                    "current_weather": True,
                },
                timeout=10,
            ).json()
            cw = weather["current_weather"]
            return (f"Weather in {loc['name']}: {cw['temperature']}°C, "
                    f"wind {cw['windspeed']} km/h")
    except Exception:
        pass

    return f"Could not fetch weather for {city} (APIs unavailable)"


def calculate(expression: str) -> str:
    """Evaluate a math expression. Supports +, -, *, /, ** (power), and parentheses.
    Examples: '15 * 7', '2 ** 10', '(100 + 50) / 3'
    """
    try:
        allowed = set("0123456789+-*/.() ")
        if not all(c in allowed for c in expression):
            return "Error: Only numbers and operators (+-*/.) are allowed"
        result = eval(expression)
        return f"{expression} = {result}"
    except ZeroDivisionError:
        return f"Error: Division by zero in '{expression}'"
    except Exception as e:
        return f"Error: {e}"


# ═══════════════════════════════════════════════════════════════
# AGENT & RUNNER CREATION
# ═══════════════════════════════════════════════════════════════

def create_agent() -> LlmAgent:
    """Create and return an ADK agent with OpenAI as the provider.

    Returns:
        An LlmAgent instance ready to be used with a Runner.
    """
    # TO USE OPENAI: Prefix the model string with 'openai/'
    # This triggers ADK's internal LiteLLM integration.
    raw_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if not (raw_model.startswith("openai/") or raw_model.startswith("azure/")):
        openai_model = f"openai/{raw_model}"
    else:
        openai_model = raw_model
    
    print(f"Initializing ADK Agent with OpenAI model: {openai_model}")
    
    return LlmAgent(
        name="openai_reference_agent",
        model=openai_model,
        instruction="""You are a helpful assistant with access to tools.

        Available tools:
        - get_weather: Look up current weather for any city
        - calculate: Evaluate math expressions (use Python syntax)

        Guidelines:
        - Use tools when the question requires real-time data or calculations
        - If a tool returns an error, explain the issue to the user
        - For general knowledge questions, answer directly without tools
        - Be concise and helpful""",
        tools=[get_weather, calculate],
        description="An OpenAI-powered assistant that can check weather and do math.",
    )


def create_runner(agent: LlmAgent = None) -> tuple:
    """Create a Runner and SessionService for the given agent."""
    if agent is None:
        agent = create_agent()

    session_service = InMemorySessionService()
    runner = Runner(
        agent=agent,
        app_name="openai_app",
        session_service=session_service,
    )
    return runner, session_service


# ═══════════════════════════════════════════════════════════════
# HELPER: Send a query
# ═══════════════════════════════════════════════════════════════

async def ask(runner: Runner, session_id: str, query: str) -> str:
    """Send a query to the agent and return the response text."""
    response_text = ""
    async for event in runner.run_async(
        user_id="user_openai",
        session_id=session_id,
        new_message=types.Content(
            role="user",
            parts=[types.Part(text=query)],
        ),
    ):
        if event.is_final_response():
            response_text = event.content.parts[0].text

    return response_text


# ═══════════════════════════════════════════════════════════════
# MAIN DEMO
# ═══════════════════════════════════════════════════════════════

async def main():
    """Run the OpenAI agent in a demo loop."""
    print("ADK OpenAI Agent Example")
    print("=" * 60)
    
    # Check for LiteLLM
    try:
        import litellm
    except ImportError:
        print("\n[WARNING] 'litellm' not found. Please run: pip install litellm")
        print("ADK requires 'litellm' to interface with OpenAI.\n")

    runner, session_service = create_runner()

    # Create a session
    session = await session_service.create_session(
        app_name="openai_app", user_id="user_openai"
    )

    # Demo queries
    demo_queries = [
        "What's the weather in Paris?",
        "What is (25 * 4) + 12.5?",
    ]

    for query in demo_queries:
        print(f"Query: {query}")
        try:
            response = await ask(runner, session.id, query)
            print(f"Agent: {response}\n")
        except Exception as e:
            print(f"Error: {type(e).__name__}: {e}\n")

    print("-" * 60)
    print("Interactive mode (Type 'quit' to exit):")
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ("quit", "exit", "q"):
                break
            if not user_input:
                continue
            response = await ask(runner, session.id, user_input)
            print(f"Agent: {response}\n")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {type(e).__name__}: {e}\n")


if __name__ == "__main__":
    asyncio.run(main())
