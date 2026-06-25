"""
runner.py — Executes a user's prompt against a sample input via the OpenRouter API.

Responsibilities:
  - Accept a user prompt and sample input.
  - Call OpenRouter's chat completions endpoint.
  - Return only the generated output text.
  - Handle errors gracefully with clear messages.
  - No grading or evaluation logic here.
"""

import os
import requests
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OPENROUTER_URL: str = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL: str = "openai/gpt-3.5-turbo"
DEFAULT_TEMPERATURE: float = 0.7
REQUEST_TIMEOUT_SECONDS: int = 30

# ---------------------------------------------------------------------------
# Core function
# ---------------------------------------------------------------------------


def execute_prompt(
    user_prompt: str,
    sample_input: str,
    model: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE,
) -> str:
    """
    Send a user prompt + sample input to OpenRouter and return the LLM's output.

    The user prompt is treated as a system-level instruction.
    The sample input is sent as the user message.

    Args:
        user_prompt:  The prompt written by the user (system-level instruction).
        sample_input: A concrete input to test the prompt against.
        model:        OpenRouter model identifier (default: gpt-3.5-turbo).
        temperature:  Sampling temperature (default: 0.7).

    Returns:
        The raw text response from the LLM.

    Raises:
        RuntimeError: If the API key is missing, the request fails,
                      or the response is malformed.
    """
    _api_key = _validate_api_key()

    messages = _build_messages(user_prompt, sample_input)
    payload = _build_payload(messages, model, temperature)
    headers = _build_headers(_api_key)

    data = _post_request(payload, headers)
    output = _extract_output(data)

    return output


# ---------------------------------------------------------------------------
# Reusable helper functions
# ---------------------------------------------------------------------------


def _validate_api_key() -> str:
    """Return the API key, or raise a clear error if not set."""
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. "
            "Create a .env file with:\n\n"
            "    OPENROUTER_API_KEY=your_key_here\n\n"
            "Get a free key at https://openrouter.ai/keys"
        )
    return key


def _build_messages(user_prompt: str, sample_input: str) -> list:
    """
    Build the messages array for the chat completions request.

    The user's prompt becomes the system message (sets behaviour),
    and the sample input is the user message (what to act on).
    """
    return [
        {"role": "system", "content": user_prompt.strip()},
        {"role": "user", "content": sample_input.strip()},
    ]


def _build_payload(
    messages: list,
    model: str,
    temperature: float,
) -> dict:
    """Build the JSON payload for the OpenRouter API request."""
    return {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }


def _build_headers(api_key: str) -> dict:
    """Build the HTTP headers for the OpenRouter API request."""
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def _post_request(payload: dict, headers: dict) -> dict:
    """
    Send the POST request to OpenRouter and return the parsed JSON response.

    Raises:
        RuntimeError: On network errors, HTTP errors, or timeouts.
    """
    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Could not connect to OpenRouter. "
            "Please check your internet connection."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError(
            f"OpenRouter did not respond within {REQUEST_TIMEOUT_SECONDS} seconds. "
            "Please try again or use a lighter model."
        )
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code
        detail = e.response.text[:300] if e.response.text else "No details."
        if status == 401:
            raise RuntimeError(
                "OpenRouter returned 401 Unauthorised. "
                "Check that your OPENROUTER_API_KEY is correct."
            )
        elif status == 402:
            raise RuntimeError(
                "OpenRouter returned 402 Payment Required. "
                "Your account may have insufficient credits."
            )
        elif status == 429:
            raise RuntimeError(
                "OpenRouter returned 429 Too Many Requests. "
                "Please wait a moment and try again."
            )
        else:
            raise RuntimeError(
                f"OpenRouter returned HTTP {status}: {detail}"
            )
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"OpenRouter request failed: {e}")


def _extract_output(data: dict) -> str:
    """
    Extract the assistant's message content from the OpenRouter response.

    Expected structure:
        {
            "choices": [
                {
                    "message": {
                        "content": "Hello! How can I help you?"
                    }
                }
            ]
        }

    Raises:
        RuntimeError: If the response structure is unexpected.
    """
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(
            f"Unexpected response format from OpenRouter. "
            f"Expected 'choices[0].message.content' in response. "
            f"Parsing error: {e}"
        )