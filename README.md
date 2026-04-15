---
title: MailMind
emoji: 📧
colorFrom: blue
colorTo: purple
sdk: docker
app_file: app.py
pinned: false
---

# ✦ MailMind — AI Email Triage & Response Environment

> An OpenEnv-compatible reinforcement learning environment where AI agents learn to classify emails, extract intent, assign priority, and generate professional responses.

---

## Overview

MailMind is a production-grade, text-based RL environment built on FastAPI. It simulates an email triage workflow across three progressive difficulty levels. An AI agent interacts with the environment through a strict stage-based API, receiving deterministic rewards for each action.

The environment is designed for:
- Training and evaluating LLM agents on structured NLP tasks
- Benchmarking email understanding capabilities
- Demonstrating multi-stage sequential decision making

---

## Problem Motivation

Enterprise email handling is one of the most high-volume, repetitive cognitive tasks in modern organizations. A capable AI agent must simultaneously:

1. **Understand content** — classify the email category accurately
2. **Extract semantics** — identify what the sender actually wants
3. **Prioritize correctly** — judge urgency from context clues
4. **Respond professionally** — generate empathetic, actionable replies

MailMind formalizes this as a sequential RL problem with verifiable, deterministic rewards.

---

## Architecture

```
mailmind/
├── app.py                   # FastAPI server — REST API endpoints
├── inference.py             # OpenEnv inference runner (OpenAI client format)
├── openenv.yaml             # OpenEnv specification
├── Dockerfile               # Single-process Docker container
├── requirements.txt
│
├── env/
│   ├── email_env.py         # Episode state machine (reset/step/state)
│   ├── models.py            # Pydantic models: Observation, Action, StepResult
│   ├── task_manager.py      # Email loader + stage configuration per level
│   ├── grader.py            # Deterministic graders for each action type
│   └── reward_system.py     # Weighted reward computation + penalty logic
│
├── data/
│   └── emails.json          # 12 diverse email samples (easy/medium/hard)
│
└── frontend/
    ├── index.html           # Editorial dark UI
    ├── style.css            # DM Serif Display + DM Mono aesthetic
    └── script.js            # Interactive environment client
```

---

## Observation Space

Each observation contains:

| Field | Type | Description |
|-------|------|-------------|
| `email_id` | string | Unique email identifier |
| `email_subject` | string | Email subject line |
| `email_body` | string | Full email body text |
| `current_stage` | enum | Required next action: classify / intent / priority / reply / done |
| `required_stages` | list | Ordered stages for this task level |
| `completed_stages` | list | Stages successfully completed |
| `history` | list | All previous steps with scores and feedback |
| `total_reward` | float | Cumulative episode reward |
| `step_count` | int | Steps taken so far |
| `max_steps` | int | Maximum steps before episode ends |
| `task_level` | string | easy / medium / hard |
| `done` | bool | Episode termination flag |

---

## Action Space

```json
{
  "action_type": "classify",
  "value": "complaint"
}
```

| action_type | Valid Values |
|-------------|-------------|
| `classify` | complaint, inquiry, feedback, support, billing, business, security, legal |
| `intent` | snake_case intent label (e.g., `track_order`, `refund_request`, `gdpr_request`) |
| `priority` | low, medium, high, urgent |
| `reply` | Free-form professional response text |

---

## Task Descriptions

### 🟢 Easy
**Stages:** `classify`  
**Max Steps:** 3  
**Description:** Agent receives an email and must correctly categorize it into one of 8 classes. Simple, single-intent emails are used.

### 🔵 Medium
**Stages:** `classify → intent → priority`  
**Max Steps:** 6  
**Description:** Agent must complete all three stages in order. Emails may have more nuanced language requiring careful intent extraction and priority assessment.

### 🔴 Hard
**Stages:** `classify → intent → priority → reply`  
**Max Steps:** 8  
**Description:** Full pipeline including professional response generation. Emails include multi-intent scenarios (e.g., data breach + refund + cancellation). Response graded on apology, issue acknowledgment, and resolution language.

---

## Reward Logic

### Step-wise Rewards

| Stage | Weight | Max Reward |
|-------|--------|-----------|
| classify | 0.25 | +0.25 |
| intent | 0.25 | +0.25 |
| priority | 0.20 | +0.20 |
| reply | 0.30 | +0.30 |
| **Total** | **1.00** | **+1.00** |

### Penalties

| Violation | Penalty |
|-----------|---------|
| Wrong stage action | -0.10 |
| Repeated action | -0.05 |
| Invalid value | -0.05 |

### Grader Details

**Classification:** Exact match (1.0) or partial credit for semantically close categories (0.2–0.4).

**Intent:** Exact match (1.0), substring match (0.6), or same intent group (0.5). Zero for unrelated.

**Priority:** Exact match (1.0), adjacent priority (0.5, e.g., high vs urgent), zero for wrong.

**Response (3 dimensions):**
- Apology presence — 0.30 weight
- Expected keyword coverage — 0.35 weight  
- Resolution intent language — 0.25 weight
- Length bonus (30+ words) — up to 0.10

---

## Setup Instructions

### Prerequisites
- Python 3.10+
- Docker (optional)

### Local Development

```bash
git clone <repo-url>
cd mailmind

pip install -r requirements.txt

uvicorn app:app --host 0.0.0.0 --port 7860 --reload
```

Open `http://localhost:7860` for the interactive UI.

API docs at `http://localhost:7860/docs`.

---

## Docker Usage

```bash
# Build
docker build -t mailmind .

# Run
docker run -p 7860:7860 mailmind

# Run with inference
docker run -p 7860:7860 \
  -e MODEL_NAME="meta-llama/Llama-3.1-8B-Instruct" \
  -e API_BASE_URL="https://api-inference.huggingface.co/v1" \
  -e HF_TOKEN="hf_..." \
  mailmind
```

---

## Running Inference

```bash
export ENV_BASE_URL="http://localhost:7860"
export API_BASE_URL="https://api-inference.huggingface.co/v1"
export MODEL_NAME="meta-llama/Llama-3.1-8B-Instruct"
export HF_TOKEN="hf_your_token_here"

python inference.py
```

### Output Format

```
[START] task=easy email_id=email_002 stages=['classify']
[STEP] step=1 stage=classify action='inquiry' reward=0.2500 feedback='Correct classification: inquiry'
[END] task=easy email_id=email_002 total_reward=0.2500 completed_stages=['classify'] steps=1

[START] task=medium email_id=email_005 stages=['classify', 'intent', 'priority']
[STEP] step=1 stage=classify action='business' reward=0.2500 ...
[STEP] step=2 stage=intent action='partnership' reward=0.2500 ...
[STEP] step=3 stage=priority action='high' reward=0.2000 ...
[END] task=medium email_id=email_005 total_reward=0.7000 ...
```

---

## Hugging Face Spaces Deployment

1. Create a new Space with SDK: Docker
2. Upload all project files
3. Set environment variables in Space settings:
   - `MODEL_NAME`
   - `API_BASE_URL`  
   - `HF_TOKEN`
4. The Space will automatically build and expose port 7860

The app starts immediately (no blocking startup), responds to `/health` within seconds, and serves the interactive UI at `/`.

---

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/reset` | POST | Start new episode |
| `/step` | POST | Submit an action |
| `/state` | GET | Get current observation |
| `/tasks` | GET | List all tasks |
| `/health` | GET | Health check |
| `/docs` | GET | Interactive API docs |

---

## Example API Usage

```python
import requests

BASE = "http://localhost:7860"

# Start episode
obs = requests.post(f"{BASE}/reset", json={"task_level": "hard"}).json()
print(obs["observation"]["email_subject"])

# Classify
result = requests.post(f"{BASE}/step", json={"action_type": "classify", "value": "security"}).json()
print(result["reward"])  # 0.25

# Intent
result = requests.post(f"{BASE}/step", json={"action_type": "intent", "value": "data_breach_report"}).json()
print(result["reward"])  # 0.25

# Priority
result = requests.post(f"{BASE}/step", json={"action_type": "priority", "value": "urgent"}).json()
print(result["reward"])  # 0.20

# Reply
reply = "We sincerely apologize for this security incident. We are investigating the unauthorized access immediately and will notify you of all data accessed within 24 hours."
result = requests.post(f"{BASE}/step", json={"action_type": "reply", "value": reply}).json()
print(result["reward"])  # ~0.27
print(result["done"])    # True
```

---

## License

MIT License — see LICENSE for details.
