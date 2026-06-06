# LLM Workflow Automation Service

A configurable multi-step LLM-powered workflow automation engine — define reusable workflows where each step calls an LLM with a prompt template, then executes a built-in tool. Context flows between steps. Built with Python 3.12, FastAPI, async SQLAlchemy, OpenAI SDK, PostgreSQL, and Docker.

## Business Problem

Enterprise teams repeat the same multi-step processes constantly: receive an email → summarize → classify → route to the right department. This service allows defining these workflows once as JSON configurations and triggering them via API, with the LLM handling the intelligence at each step and built-in tools handling the actions (notify, route, extract, classify).

## How It Works

```
Trigger (POST /workflows/{id}/trigger with input_data)
         ↓
  Step 0: LLM processes prompt_template + input_data
         ↓ llm_output passed to tool
  Tool 0 (e.g. "summarize") → produces tool_output
         ↓ output added to context
  Step 1: LLM processes next prompt with previous outputs in context
         ↓
  Tool 1 (e.g. "classify") → tool_output
         ↓
  Step 2: Tool "route" → assigns to team based on classification
         ↓
  Run COMPLETED — final_output saved, all step results stored
```

## Tech Stack

- **Python 3.12** + **FastAPI**
- **OpenAI SDK** — LLM calls per step (swappable via `OPENAI_BASE_URL`)
- **SQLAlchemy 2.0** async + **asyncpg**
- **Alembic** migrations
- **PostgreSQL 16** with JSON columns for step definitions
- **Docker** & **Docker Compose**

## Built-in Tools

| Tool | Description |
|------|-------------|
| `summarize` | Returns LLM output as structured summary |
| `classify` | Extracts classification label from LLM output |
| `extract` | Parses JSON from LLM output (entity extraction) |
| `notify` | Simulates sending email/Slack notification |
| `route` | Routes to team based on LLM classification result |

## Features

- Define workflows as JSON (name, steps, prompt templates)
- Each step has: name, tool, description, prompt_template (with `{variable}` interpolation)
- Context propagation: `step_0_output`, `step_1_output` available in subsequent steps
- Full run history with per-step token counts, durations, LLM outputs
- Workflow deactivation without data loss
- Compatible with any OpenAI-compatible API (Ollama, Mistral, etc.)

## Example Workflow — Email Triage

```json
{
  "name": "Email Triage Workflow",
  "trigger_description": "Triggered when a new support email arrives",
  "steps": [
    {
      "name": "Summarize Email",
      "tool": "summarize",
      "description": "Summarize the email in 2 sentences",
      "prompt_template": "Summarize this email in 2 sentences:\n\n{email_body}"
    },
    {
      "name": "Classify Priority",
      "tool": "classify",
      "description": "Classify as URGENT, BILLING, TECHNICAL, or GENERAL",
      "prompt_template": "Classify this email summary into one of: URGENT, BILLING, TECHNICAL, GENERAL.\nSummary: {step_0_output}\nRespond with only the category."
    },
    {
      "name": "Route to Team",
      "tool": "route",
      "description": "Route to appropriate team",
      "prompt_template": "Category: {step_1_output}"
    }
  ]
}
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/workflows` | Define new workflow |
| GET | `/api/v1/workflows` | List active workflows |
| POST | `/api/v1/workflows/{id}/trigger` | Trigger workflow run |
| GET | `/api/v1/workflows/{id}/runs` | Run history |
| DELETE | `/api/v1/workflows/{id}` | Deactivate workflow |

## Running Locally

```bash
export OPENAI_API_KEY=sk-...
docker-compose up --build
# Docs: http://localhost:8004/docs
```

## Design Patterns

- **Chain of Responsibility** — steps execute in sequence, passing context forward
- **Strategy Pattern** — tool implementations as a named function registry
- **Template Method Pattern** — `prompt_template.format(**context)` per step
- **Command Pattern** — each workflow run is a discrete, logged execution unit
- **Repository Pattern** — SQLAlchemy async session abstraction
