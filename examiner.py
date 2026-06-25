"""
examiner.py — AI-powered prompt grader using OpenRouter.

Input:
  - current level (id, title, objective)
  - principles to evaluate
  - student prompt
  - model output (the LLM's response to the student's prompt)

The examiner:
  - Evaluates ONLY the current level's principles
  - Identifies weaknesses with exact quotes from the student's prompt
  - Asks ONE guiding question per failed principle
  - NEVER rewrites the student's prompt
  - Returns structured JSON with per-principle results and overall verdict

Example output:
  {
    "level": 2,
    "principles": [
      {
        "name": "Structure Request",
        "pass": false,
        "weakness": "Missing any mention of JSON or structured format.",
        "question": "What output format would best organise this data?"
      }
    ],
    "verdict": "revise"
  }
"""

import os
import json
import requests
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

OPENROUTER_URL: str = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL: str = "openai/gpt-3.5-turbo"
REQUEST_TIMEOUT_SECONDS: int = 30

# ---------------------------------------------------------------------------
# Examiner system prompt (constant — sets behaviour)
# ---------------------------------------------------------------------------

EXAMINER_SYSTEM_PROMPT = (
    "You are an encouraging prompt engineering examiner. Your job is to evaluate "
    "a student's prompt based on the given level's principles, with a lenient and supportive approach.\n\n"
    "RULES:\n"
    "1. Evaluate ONLY the principles listed for the current level — ignore everything else.\n"
    "2. Be lenient: if the student's prompt shows a reasonable attempt at satisfying a principle, "
    "even if imperfectly, mark it as pass (true). Only fail a principle if it is clearly missing or "
    "completely incorrect.\n"
    "3. For each principle, determine pass (true) or fail (false).\n"
    "4. If fail, briefly describe what is missing — do not be harsh.\n"
    "5. Ask exactly ONE simple, encouraging guiding question per failed principle.\n"
    "6. NEVER rewrite or improve the student's prompt — only judge it.\n"
    "6. Use the model output as supporting evidence (does the prompt produce good results?).\n"
    "7. Return ONLY valid JSON. No explanations, no markdown fencing.\n"
    "8. The verdict is 'pass' if ALL principles pass, otherwise 'revise'."
)

# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


def evaluate_prompt(
    student_prompt: str,
    model_output: str,
    level_id: int,
    level_title: str,
    objective: str,
    principles: List[Dict[str, str]],
) -> Dict:
    """
    Grade a student's prompt against the current level's principles.

    Args:
        student_prompt: The prompt the student wrote.
        model_output:   The LLM's response when the student's prompt was executed.
        level_id:       Current level number (1–5).
        level_title:    Human-readable level title (e.g. "Basic — Role & Instruction").
        objective:      The learning objective for this level.
        principles:     List of dicts with 'name' and 'description' keys.

    Returns:
        Dict with structure:
        {
            "level": int,
            "principles": [
                {
                    "name": str,
                    "pass": bool,
                    "weakness": str,   # empty string if passed
                    "question": str    # empty string if passed
                }
            ],
            "verdict": "pass" | "revise"
        }

    Raises:
        RuntimeError: If the API key is missing, the request fails,
                      or the response cannot be parsed as valid JSON.
    """
    _api_key = _validate_api_key()

    # Build the evaluation prompt
    user_message = _build_evaluation_message(
        student_prompt=student_prompt,
        model_output=model_output,
        level_id=level_id,
        level_title=level_title,
        objective=objective,
        principles=principles,
    )

    messages = [
        {"role": "system", "content": EXAMINER_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    payload = {
        "model": DEFAULT_MODEL,
        "messages": messages,
        "temperature": 0.3,
    }

    headers = {
        "Authorization": f"Bearer {_api_key}",
        "Content-Type": "application/json",
    }

    raw_text = _post_request(payload, headers)
    result = _parse_json_response(raw_text)

    # Validate expected top-level keys
    if "level" not in result or "principles" not in result or "verdict" not in result:
        raise RuntimeError(
            "Examiner response is missing required keys "
            "('level', 'principles', 'verdict'). "
            f"Received keys: {list(result.keys())}"
        )

    # Ensure level matches
    result["level"] = level_id

    return result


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


def _build_evaluation_message(
    student_prompt: str,
    model_output: str,
    level_id: int,
    level_title: str,
    objective: str,
    principles: List[Dict[str, str]],
) -> str:
    """Build the user message that describes the evaluation task to the examiner LLM."""
    lines = []
    lines.append(f"Level: {level_id}")
    lines.append(f"Level Title: {level_title}")
    lines.append(f"Objective: {objective}")
    lines.append("")
    lines.append("Principles to evaluate:")
    for p in principles:
        lines.append(f"- {p['name']}: {p['description']}")
    lines.append("")
    lines.append("--- STUDENT PROMPT ---")
    lines.append(student_prompt.strip())
    lines.append("")
    lines.append("--- MODEL OUTPUT ---")
    lines.append(model_output.strip() if model_output else "(No output available)")
    lines.append("")
    lines.append("--- EVALUATION INSTRUCTIONS ---")
    lines.append(
        "For EACH principle, determine if the student's prompt satisfies it. "
        "Return your analysis as a JSON object with exactly this structure:\n"
        '{\n'
        '  "level": ' + str(level_id) + ',\n'
        '  "principles": [\n'
        '    {\n'
        '      "name": "Principle Name",\n'
        '      "pass": true or false,\n'
        '      "weakness": "Quote the exact weak phrase or describe what\'s missing",\n'
        '      "question": "One guiding question to help the student improve"\n'
        '    }\n'
        '  ],\n'
        '  "verdict": "pass" or "revise"\n'
        '}\n\n'
        'If a principle passes, set "weakness" and "question" to empty strings.\n'
        'If ALL principles pass, verdict is "pass". Otherwise it is "revise".\n'
        'Return ONLY the JSON object — no additional text, markdown, or code fences.'
    )
    return "\n".join(lines)


def _post_request(payload: dict, headers: dict) -> str:
    """
    Send the POST request to OpenRouter and return the raw response text.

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
        data = response.json()
        return data["choices"][0]["message"]["content"]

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
    except (KeyError, IndexError) as e:
        raise RuntimeError(
            f"Unexpected response format from OpenRouter. "
            f"Expected 'choices[0].message.content'. Error: {e}"
        )


def _parse_json_response(raw_text: str) -> Dict:
    """
    Parse the examiner LLM's response as JSON.

    Handles cases where the LLM wraps JSON in markdown code fences
    (```json ... ``` or ``` ... ```).

    Raises:
        RuntimeError: If the text cannot be parsed as valid JSON.
    """
    cleaned = raw_text.strip()

    # Strip markdown code fences if present
    if cleaned.startswith("```"):
        # Remove opening fence (```json or ```)
        first_newline = cleaned.find("\n")
        if first_newline != -1:
            cleaned = cleaned[first_newline:]
        # Remove closing fence
        end_fence = cleaned.rfind("```")
        if end_fence != -1:
            cleaned = cleaned[:end_fence]
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"Failed to parse examiner response as JSON: {e}\n"
            f"Raw response:\n{raw_text}"
        )