"""
Example 13: ADK Multi-Agent Pipeline with Real YAML Config
==========================================================
This example demonstrates loading agent configurations from an
ACTUAL yaml file on disk (configs/agents.yaml) — not inline strings.

What makes this different from example_11:
  - Config lives in a separate file: configs/agents.yaml
  - Per-agent generation config (temperature, tokens) from YAML
  - Global defaults with per-agent overrides
  - Environment variable overrides at load time
  - Schema validation before agents are built
  - Multi-agent sequential pipeline driven entirely by the YAML

Project structure:
  week-02-framework-basics/
    configs/
      agents.yaml          ← the real config file loaded here
    examples/
      example_13_adk_yaml_pipeline.py   ← this file

Requires:
  - GOOGLE_API_KEY in your environment
  - pip install pyyaml

Run:
  python week-02-framework-basics/examples/example_13_adk_yaml_pipeline.py
"""

import asyncio
import logging
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv("config/.env")
load_dotenv()

logging.getLogger("google_genai.types").setLevel(logging.ERROR)

from opentelemetry import trace as otel_trace
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types


# ================================================================
# Phoenix Tracing
# ================================================================

def setup_phoenix() -> bool:
    """
    Start Phoenix dashboard (or connect to an already-running instance) and
    register it as the global OTEL TracerProvider.
    ADK's native tracer uses the global OTEL provider, so spans are sent to
    Phoenix automatically with no extra instrumentation needed.
    """
    try:
        import socket
        import phoenix as px
        from phoenix.otel import register

        # Check if Phoenix is already running on port 6006
        def _phoenix_running() -> bool:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(1)
                return s.connect_ex(("127.0.0.1", 6006)) == 0

        if _phoenix_running():
            print("[OK] Phoenix already running → connecting to existing instance")
        else:
            px.launch_app()
            print("[OK] Phoenix launched")

        # Sets this as the global OTEL TracerProvider — ADK picks it up
        register(project_name="adk-yaml-pipeline")

        print("     Traces → http://localhost:6006\n")
        return True
    except ImportError:
        print("[SKIP] Phoenix not installed.")
        print("       pip install arize-phoenix arize-phoenix-otel")
        print("       Continuing without tracing...\n")
        return False


# ================================================================
# Config Loader
# ================================================================

CONFIG_PATH = Path(__file__).parent.parent / "configs" / "agents.yaml"

REQUIRED_AGENT_FIELDS = {"name", "instruction"}


def load_config(path: Path = CONFIG_PATH) -> dict:
    """
    Load and validate the YAML config file.
    Applies environment variable overrides after loading.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Config file not found: {path}\n"
            f"Expected at: {path.resolve()}"
        )

    with open(path, "r") as f:
        config = yaml.safe_load(f)

    # --- Validate structure ---
    if "agents" not in config or not isinstance(config["agents"], list):
        raise ValueError("YAML config must contain a top-level 'agents' list.")

    for agent_conf in config["agents"]:
        missing = REQUIRED_AGENT_FIELDS - set(agent_conf.keys())
        if missing:
            raise ValueError(
                f"Agent '{agent_conf.get('name', '?')}' is missing required fields: {missing}"
            )

    # --- Environment variable overrides ---
    if google_model := os.getenv("GOOGLE_MODEL"):
        config.setdefault("defaults", {})["model"] = google_model

    if max_tokens := os.getenv("MAX_TOKENS"):
        config.setdefault("defaults", {})["max_output_tokens"] = int(max_tokens)

    if topic := os.getenv("PIPELINE_TOPIC"):
        config.setdefault("pipeline", {})["_topic_override"] = topic

    return config


def build_agent(agent_conf: dict, defaults: dict) -> LlmAgent:
    """
    Build a single LlmAgent from a YAML agent block + global defaults.
    Per-agent settings override defaults.
    """
    # Merge defaults ← per-agent generate_content_config
    gen_conf_raw = {**defaults, **agent_conf.get("generate_content_config", {})}

    gen_config = types.GenerateContentConfig(
        temperature=gen_conf_raw.get("temperature", 0.7),
        max_output_tokens=gen_conf_raw.get("max_output_tokens", 600),
    )

    return LlmAgent(
        name=agent_conf["name"],
        model=agent_conf.get("model", defaults.get("model", "gemini-2.5-flash")),
        instruction=agent_conf["instruction"].strip(),
        description=agent_conf.get("description", ""),
        generate_content_config=gen_config,
    )


def build_pipeline(config: dict) -> list[LlmAgent]:
    """Build all agents from config, in order."""
    defaults = config.get("defaults", {})
    agents = [build_agent(a, defaults) for a in config["agents"]]

    print(f"\n{'='*60}")
    print(f"Pipeline loaded from: {CONFIG_PATH.resolve()}")
    print(f"{'='*60}")
    for agent in agents:
        print(f"  ✓ [{agent.name}]  model={agent.model}")
    print()

    return agents


# ================================================================
# Pipeline Runner
# ================================================================

async def run_pipeline(agents: list[LlmAgent], topic: str, pipeline_conf: dict) -> None:
    """
    Run agents sequentially: each agent receives the previous agent's output.
    All agent spans are children of a single root span so Phoenix shows
    one unified trace instead of separate unrelated invocations.
    """
    app_name = pipeline_conf.get("app_name", "yaml_pipeline")
    user_id = pipeline_conf.get("user_id", "user1")

    print(f"Topic: {topic}")
    print(f"Pipeline: {' → '.join(a.name for a in agents)}\n")
    print("=" * 60)

    tracer = otel_trace.get_tracer("adk-yaml-pipeline")

    # Root span: everything inside becomes a child → one trace in Phoenix
    with tracer.start_as_current_span(
        f"pipeline: {topic[:60]}",
        attributes={
            "pipeline.topic": topic,
            "pipeline.agents": ", ".join(a.name for a in agents),
            "pipeline.agent_count": len(agents),
        },
    ):
        accumulated_context = topic

        for i, agent in enumerate(agents):
            # Per-agent child span for clear labelling in the trace tree
            with tracer.start_as_current_span(
                f"agent: {agent.name}",
                attributes={"agent.index": i, "agent.model": agent.model},
            ):
                session_service = InMemorySessionService()
                runner = Runner(
                    agent=agent,
                    app_name=app_name,
                    session_service=session_service,
                )
                session = await session_service.create_session(
                    app_name=app_name, user_id=user_id
                )

                print(f"\n[{i+1}/{len(agents)}] Running: {agent.name.upper()}")
                print("-" * 40)

                response_text = ""
                async for event in runner.run_async(
                    user_id=user_id,
                    session_id=session.id,
                    new_message=types.Content(
                        role="user",
                        parts=[types.Part(text=accumulated_context)],
                    ),
                ):
                    if event.is_final_response() and event.content and event.content.parts:
                        response_text = event.content.parts[0].text

                print(response_text)

                # Chain: next agent gets all prior context
                accumulated_context = (
                    f"TOPIC: {topic}\n\n"
                    f"=== {agent.name.upper()} OUTPUT ===\n{response_text}"
                )

    print("\n" + "=" * 60)
    print("Pipeline complete.")
    print("=" * 60)


# ================================================================
# Entry Point
# ================================================================

if __name__ == "__main__":
    # 1. Start Phoenix tracing (must happen before any ADK calls)
    tracing_active = setup_phoenix()

    # 2. Load & validate config from disk
    config = load_config()

    # 3. Build the agent pipeline
    agents = build_pipeline(config)

    # 4. Resolve topic — priority: PIPELINE_TOPIC env var > Python default (YAML does not set this)
    DEFAULT_TOPIC = "The impact of AI on Developer productivity"
    topic = config.get("pipeline", {}).get("_topic_override") or DEFAULT_TOPIC
    pipeline_conf = config.get("pipeline", {})

    # 5. Run
    asyncio.run(run_pipeline(agents, topic, pipeline_conf))

    if tracing_active:
        print("\n" + "=" * 60)
        print("PHOENIX TRACES → http://localhost:6006")
        print("=" * 60)
        print("  Look for 3 root spans (researcher → analyst → writer).")
        print("  Each span shows: prompt, response, token count, latency.")
        print("  Nested child spans = individual Gemini API calls.")
        print("=" * 60)
