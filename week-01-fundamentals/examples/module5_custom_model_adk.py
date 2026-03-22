import asyncio
import os
from typing import Optional, List, Generator, AsyncGenerator, Any, Union
from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Setup minimal session service for local run
session_service = InMemorySessionService()

# --- OPTION 1: Using LiteLLM (Easiest for OpenAI, Anthropic, etc.) ---
# Google ADK has built-in support for LiteLLM. 
# You just need to provide the model string in 'provider/model' format.
def run_litellm_example():
    print("\n--- LiteLLM Example ---")
    # Note: Requires 'pip install litellm' and appropriate environment variables (e.g. OPENAI_API_KEY)
    # agent = LlmAgent(
    #     model='openai/gpt-4o', 
    #     instructions="You are a helpful assistant."
    # )
    # print("Agent created with LiteLLM model string.")
    print("To use LiteLLM, simply pass 'openai/gpt-4o' or 'anthropic/claude-3-opus' to the model parameter.")

# --- OPTION 2: Implementing a custom BaseLlm class ---
class MyCustomLlm(BaseLlm):
    """A minimal custom LLM implementation that just echoes the input."""
    
    @classmethod
    def supported_models(cls) -> List[str]:
        # This regex determines which model strings trigger this class in LLMRegistry
        return [r"echo-model-.*"]

    def generate_content(
        self, 
        request: LlmRequest, 
        stream: bool = False,
        **kwargs: Any
    ) -> Union[LlmResponse, Generator[LlmResponse, None, None]]:
        # For a real implementation, you would call your custom API here.
        # Here we just mock a response.
        text_input = request.contents[-1].parts[0].text if request.contents else "Hello"
        
        response_text = f"Custom Echo Model says: {text_input}"
        
        # Build the Gemini-compatible response structure ADK expects
        candidate = types.Candidate(
            content=types.Content(
                role="model",
                parts=[types.Part(text=response_text)]
            ),
            finish_reason=types.FinishReason.STOP
        )
        
        response = LlmResponse(
            content=candidate.content,
            finish_reason=candidate.finish_reason
        )
        
        if stream:
            # In streaming mode, you would yield chunks.
            # Here we just yield one final chunk for simplicity.
            yield response
        else:
            return response

    async def generate_content_async(
        self, 
        request: LlmRequest, 
        stream: bool = False,
        **kwargs: Any
    ) -> AsyncGenerator[LlmResponse, None]:
        # Minimal async implementation using yield
        text_input = request.contents[-1].parts[0].text if request.contents else "Hello"
        response_text = f"Custom Echo Model says: {text_input}"
        
        candidate = types.Candidate(
            content=types.Content(
                role="model",
                parts=[types.Part(text=response_text)]
            ),
            finish_reason=types.FinishReason.STOP
        )
        
        yield LlmResponse(
            content=candidate.content,
            finish_reason=candidate.finish_reason
        )

async def run_custom_class_example():
    print("\n--- Custom Class Example ---")
    custom_model_instance = MyCustomLlm(model="echo-model-v1")
    
    agent = LlmAgent(
        name="custom_echo_agent",
        model=custom_model_instance,
        instruction="You are a custom echo agent."
    )
    
    # ADK uses a Runner to manage the conversation flow
    runner = Runner(
        agent=agent,
        app_name="custom_app",
        session_service=session_service
    )
    
    # Create a session
    session = await session_service.create_session(app_name="custom_app", user_id="user1")
    
    query = "Tell me a joke"
    print(f"User: {query}")
    
    async for event in runner.run_async(
        user_id="user1",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=query)])
    ):
        if event.is_final_response():
             print(f"Agent: {event.content.parts[0].text}")

if __name__ == "__main__":
    # run_litellm_example()
    asyncio.run(run_custom_class_example())
