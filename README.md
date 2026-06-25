# Prompt Doctor

## Overview

Prompt Doctor is an AI-powered learning platform that helps users improve their prompt engineering skills through progressive challenges. Instead of simply generating responses, the application evaluates the quality of user-written prompts and provides constructive feedback.

Users progress through five difficulty levels, with each level introducing a new prompt engineering concept. An AI examiner grades the prompt, explains weaknesses, and unlocks the next level only after the current level is successfully completed.

---

## Features

* Progressive 5-level learning system
* AI-based prompt evaluation
* Constructive feedback with weaknesses
* Incremental difficulty progression
* Domain selection (Customer Support, Healthcare, Legal, etc.)
* Live prompt execution
* Pass/Revise workflow
* Progress tracking

---

## Tech Stack

* Python
* Streamlit
* OpenRouter API
* Large Language Model (LLM)

---

## Project Structure

```text
prompt_doctor/
│
├── app.py              # Streamlit UI — main entry point
├── examiner.py         # AI-powered prompt evaluation logic
├── levels.py           # Level definitions & domain list
├── runner.py           # Prompt execution via OpenRouter API
├── prompts/            # Directory for prompt templates (future use)
├── assets/             # Directory for static assets (future use)
├── requirements.txt    # Python dependencies
├── .env                # Environment variables (API key)
├── .env.example        # Example environment file
└── README.md           # Project documentation
```

---

## Difficulty Levels

### Level 1 – Basic

* Assign a role
* Write a clear instruction

### Level 2 – Structured

* Return structured output
* Follow a schema

### Level 3 – Few-shot

* Include examples
* Handle ambiguous inputs

### Level 4 – Reasoning

* Solve multi-step tasks
* Apply logical reasoning

### Level 5 – Robust

* Handle noisy or adversarial inputs
* Apply defensive constraints

---

## How It Works

1. Select a domain.
2. Read the current task.
3. Write a prompt.
4. Submit the prompt.
5. AI Examiner evaluates it.
6. Receive feedback.
7. Revise until passing.
8. Unlock the next level.

---

## Installation

```bash
git clone <repository-url>

cd prompt_doctor

pip install -r requirements.txt
```

Create a `.env` file.

```env
OPENROUTER_API_KEY=your_api_key_here
```

Run the application.

```bash
streamlit run app.py
```

---

## Future Improvements

* User authentication
* Prompt history
* Leaderboard
* Multiple AI judges
* Difficulty analytics
* Certificates

---

## License

Educational project developed for Prompt Engineering Lab.
