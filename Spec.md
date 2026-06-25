# SPEC.md

# Prompt Doctor Specification

## Project Name

Prompt Doctor

---

# Purpose

Prompt Doctor is a prompt engineering training application that teaches users how to write better prompts using AI-generated feedback and incremental learning.

The objective is to improve prompt-writing skills rather than simply generating AI responses.

---

# Target Users

* Students
* Beginners in Prompt Engineering
* AI Enthusiasts
* Developers

---

# Functional Requirements

### FR-1 Domain Selection

The user shall be able to choose a domain before starting.

Example domains:

* Customer Support
* Healthcare
* Legal
* Education
* Finance

---

### FR-2 Level Progression

The system shall contain five learning levels.

The next level unlocks only after successfully passing the current level.

---

### FR-3 Prompt Submission

The user shall enter a prompt into the editor and submit it for evaluation.

---

### FR-4 Prompt Evaluation

The AI Examiner shall evaluate the submitted prompt based on the principles of the current level.

---

### FR-5 Feedback

The examiner shall provide:

* Pass/Fail
* Weaknesses
* Missing elements
* One guiding question

The examiner must not rewrite the user's prompt.

---

### FR-6 Live Execution

The user's prompt shall be executed on a sample input to demonstrate its effectiveness.

---

## Difficulty Levels

| Level | Objective                |
| ----- | ------------------------ |
| 1     | Role + Clear Instruction |
| 2     | Structured Output        |
| 3     | Few-shot Examples        |
| 4     | Reasoning                |
| 5     | Robustness               |

---

## System Workflow

```text
User
 │
 ▼
Choose Domain
 │
 ▼
Select Level
 │
 ▼
Write Prompt
 │
 ▼
Submit
 │
 ▼
Runner executes prompt
 │
 ▼
Examiner evaluates prompt
 │
 ▼
Feedback
 │
 ├── Revise
 │
 └── Pass
      │
      ▼
Unlock Next Level
```

---

## Examiner Rules

The examiner must:

* Judge only the current level
* Be specific
* Quote weaknesses
* Ask one guiding question
* Never rewrite prompts
* Return structured JSON

---

## Expected JSON Response

```json
{
  "level": 2,
  "principles": [
    {
      "name": "Output Format",
      "pass": false,
      "weakness": "Missing JSON schema.",
      "question": "What fields should always be returned?"
    }
  ],
  "verdict": "revise"
}
```

---

## Folder Structure

```text
prompt_doctor/
│
├── app.py              # Streamlit UI — main entry point
├── examiner.py         # AI-powered prompt evaluation logic
├── runner.py           # Prompt execution via OpenRouter API
├── levels.py           # Level definitions & domain list
├── prompts/            # Directory for prompt templates (future use)
├── assets/             # Directory for static assets (future use)
├── requirements.txt    # Python dependencies
├── .env                # Environment variables (API key)
├── .env.example        # Example environment file
└── README.md           # Project documentation
```

---

## Non-Functional Requirements

* Simple user interface
* Fast response time
* Consistent grading
* JSON-based communication
* Modular code structure

---

## Future Scope

* Multiple examiner models
* User login
* Progress persistence
* Prompt history
* Performance analytics
* Achievement badges

---

## Success Criteria

The project is considered complete when:

* Users can complete all five levels.
* AI evaluates prompts consistently.
* Feedback helps users improve prompts.
* Level progression works correctly.
* The application runs successfully using Streamlit and OpenRouter. 
