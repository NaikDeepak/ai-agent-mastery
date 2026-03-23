"""
Example 09 (Traced): ADK Sequential Agent with Phoenix Tracing
==============================================================
This script demonstrates the same sequential pipeline as Example 09,
but with Arize Phoenix tracing enabled.

Trace visibility:
- The full "research_pipeline" trace.
- Individual child spans for each agent: researcher, analyst, writer.
- LLM input/output details for each step.

Run: python week-02-framework-basics/examples/example_09_traced_sequential_agent.py
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv("config/.env")
load_dotenv()

# ================================================================
# Step 1: Initialize Phoenix Tracing
# ================================================================
def setup_phoenix():
    """Start Phoenix and instrument Google GenAI."""
    try:
        import phoenix as px
        from phoenix.otel import register
        from openinference.instrumentation.google_genai import GoogleGenAIInstrumentor

        # 1. Launch Phoenix dashboard (default: http://localhost:6006)
        px.launch_app()
        
        # 2. Register the tracer provider
        tracer_provider = register()
        
        # 3. Instrument Google GenAI (used by ADK)
        GoogleGenAIInstrumentor().instrument(tracer_provider=tracer_provider)
        
        print(f"\n[OK] Phoenix tracing is active!")
        print(f"Dashboard: http://localhost:6006\n")
        return True
    except ImportError as e:
        print(f"\n[ERROR] Phoenix instrumentation failed: {e}")
        print("Run: pip install arize-phoenix openinference-instrumentation-google-genai\n")
        return False

# Setup tracing before importing ADK/GenAI
tracing_active = setup_phoenix()

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Use the same model if configured, else default to gemini-2.5-flash
model = os.getenv("GOOGLE_MODEL_1", "gemini-2.5-flash")

# ================================================================
# Step 2: Define Sequential Pipeline
# ================================================================

# -- Agent 1: Researcher --
researcher = LlmAgent(
    name="researcher",
    model=model,
    instruction="""You are a research assistant. When given a topic,
    list 3 key facts about it. Be extremely concise.""",
)

# -- Agent 2: Analyst --
analyst = LlmAgent(
    name="analyst",
    model=model,
    instruction="""Analyze the facts provided. Identify one surprising insight.
    Be very brief (1 sentence).""",
)

# -- Agent 3: Writer --
writer = LlmAgent(
    name="writer",
    model=model,
    instruction="""Write a one-sentence catchy headline summarizing the research.""",
)

# -- The Pipeline --
pipeline = SequentialAgent(
    name="research_pipeline",
    sub_agents=[researcher, analyst, writer],
)

# ================================================================
# Step 3: Run the Pipeline
# ================================================================

async def run_traced_pipeline():
    print(f"Running pipeline for topic: 'The future of quantum computing'...")
    
    session_service = InMemorySessionService()
    runner = Runner(
        agent=pipeline,
        app_name="traced_pipeline_app",
        session_service=session_service,
    )

    session = await session_service.create_session(
        app_name="traced_pipeline_app", user_id="user_phoenix"
    )

    # Run the pipeline
    async for event in runner.run_async(
        user_id="user_phoenix",
        session_id=session.id,
        new_message=types.Content(
            role="user",
            parts=[types.Part(text="Future of quantum computing")],
        ),
    ):
        if event.is_final_response() and event.content.parts:
            agent_name = getattr(event, "author", "agent")
            print(f"[{agent_name}] {event.content.parts[0].text}")

    print("\nPipeline complete! Check the Phoenix trace.")
    
    if tracing_active:
        print("\nKeep this script running while you inspect the trace.")
        print("Press Ctrl+C to stop.")
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("\nShutting down...")

if __name__ == "__main__":
    asyncio.run(run_traced_pipeline())
