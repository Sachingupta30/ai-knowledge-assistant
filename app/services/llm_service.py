from anthropic import Anthropic, APIError, APITimeoutError
from app.config import settings
from google import genai
import logging

logger = logging.getLogger(__name__)
# client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
client = genai.Client(api_key=settings.GEMINI_API_KEY)

MODEL_NAME = "gemini-2.5-flash-lite"
# MODEL_NAME = "claude-sonnet-4-6"

def ask_llm(prompt: str, temperature: float = 0.2, max_tokens: int = 500) -> str:
    """A simple, non-streaming call — used for query rewriting."""
    # response = client.messages.create(
    #     model=MODEL_NAME,
    #     max_tokens=max_tokens,
    #     temperature=temperature,
    #     messages=[{"role": "user", "content": prompt}]
    # )
    # return response.content[0].text

    # for gemini, use:
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[prompt]
    )
    return response.text


def ask_llm_streaming(prompt: str, temperature: float = 0.2, max_tokens: int = 500):
    """Streams the LLM response piece by piece (Phase 1, Topic 11)."""
    from google.genai import types
    try:
        with client.models.generate_content_stream(
            model=MODEL_NAME,
            contents=[prompt],
            config=types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        ) as stream:
            for chunk in stream:
                if chunk.text:
                    yield chunk.text
    except APITimeoutError:
        logger.error("LLM request timed out")
        yield "\n\n[Sorry, the response took too long. Please try again.]"
    except APIError as e:
        logger.error(f"LLM API error: {e}")
        yield "\n\n[Sorry, something went wrong generating a response. Please try again.]"



# def ask_llm_streaming(prompt: str, temperature: float = 0.2, max_tokens: int = 500):
#     try:
#         with client.messages.stream(
#             model=MODEL_NAME,
#             max_tokens=max_tokens,
#             temperature=temperature,
#             messages=[{"role": "user", "content": prompt}]
#         ) as stream:
#             for text_chunk in stream.text_stream:
#                 yield text_chunk
#     except APITimeoutError:
#         logger.error("LLM request timed out")
#         yield "\n\n[Sorry, the response took too long. Please try again.]"
#     except APIError as e:
#         logger.error(f"LLM API error: {e}")
#         yield "\n\n[Sorry, something went wrong generating a response. Please try again.]"