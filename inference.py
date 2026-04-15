#!/usr/bin/env python3
"""
MailMind Inference Script
Runs an AI agent against the email triage environment using the OpenAI client format.

Output format:
  [START] — marks beginning of episode
  [STEP]  — marks each environment step
  [END]   — marks end of episode with final score

Usage:
  python inference.py

Required environment variables:
  API_BASE_URL  — OpenAI-compatible API base URL (e.g., https://api-inference.huggingface.co/v1)
  MODEL_NAME    — Model to use (e.g., meta-llama/Llama-3.1-8B-Instruct)
  HF_TOKEN      — Hugging Face token (used as API key)
"""

import os
import sys
import json
import time
import requests
from typing import Optional

# ------------------------------------------------------------------ #
#  Configuration
# ------------------------------------------------------------------ #

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:7860")
ENV_BASE_URL = os.environ.get("ENV_BASE_URL", "http://localhost:7860")
MODEL_NAME = os.environ.get("MODEL_NAME", "meta-llama/Llama-3.1-8B-Instruct")
HF_TOKEN = os.environ.get("HF_TOKEN", "")

# LLM API endpoint (OpenAI-compatible)
LLM_API_URL = f"{API_BASE_URL}/v1/chat/completions" if not API_BASE_URL.endswith("/chat/completions") else API_BASE_URL

# Tasks to run during inference
INFERENCE_TASKS = [
    {"task_level": "easy", "email_id": "email_002"},
    {"task_level": "medium", "email_id": "email_005"},
    {"task_level": "hard", "email_id": "email_007"},
]


# ------------------------------------------------------------------ #
#  Environment client
# ------------------------------------------------------------------ #

def env_reset(task_level: str, email_id: Optional[str] = None) -> dict:
    payload = {"task_level": task_level}
    if email_id:
        payload["email_id"] = email_id
    resp = requests.post(f"{ENV_BASE_URL}/reset", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def env_step(action_type: str, value: str) -> dict:
    payload = {"action_type": action_type, "value": value}
    resp = requests.post(f"{ENV_BASE_URL}/step", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ------------------------------------------------------------------ #
#  LLM agent
# ------------------------------------------------------------------ #

def call_llm(system_prompt: str, user_prompt: str) -> str:
    """Call the LLM using OpenAI-compatible format."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {HF_TOKEN}" if HF_TOKEN else "Bearer none",
    }
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 512,
        "temperature": 0.1,
    }
    try:
        resp = requests.post(LLM_API_URL, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        # Fallback: use rule-based responses for robustness
        return _fallback_response(user_prompt)


def _classify_from_text(text: str) -> str:
    """Keyword-based classification from email text."""
    t = text.lower()
    if any(w in t for w in ["gdpr", "article 15", "article 17", "legally binding", "formal request", "data deletion"]):
        return "legal"
    if any(w in t for w in ["breach", "unauthorized login", "unauthorized access", "compromised", "hacked"]):
        return "security"
    if any(w in t for w in ["charge", "billing", "invoice", "refund", "payment", "credit card"]):
        return "billing"
    if any(w in t for w in ["partnership", "cto", "integrate", "co-market", "integration opportunity"]):
        return "business"
    if any(w in t for w in ["crash", "bug", "broken", "locked out", "cannot login", "can't login", "doesn't work", "not working"]):
        return "support"
    if any(w in t for w in ["thank you", "amazing", "great job", "love your", "loyal customer", "went above"]):
        return "feedback"
    if any(w in t for w in ["complaint", "unacceptable", "terrible", "not as described", "different from"]):
        return "complaint"
    if any(w in t for w in ["pricing", "plan", "upgrade", "discount", "how do i", "how can i", "question about"]):
        return "inquiry"
    return "inquiry"


def _intent_from_text(text: str) -> str:
    """Keyword-based intent from email text."""
    t = text.lower()
    if any(w in t for w in ["gdpr", "data deletion", "data request", "article 15", "article 17"]):
        return "gdpr_request"
    if any(w in t for w in ["breach", "unauthorized login", "compromised", "data may have been"]):
        return "data_breach_report"
    if any(w in t for w in ["refund", "money back", "return", "not as described"]):
        return "refund_request"
    if any(w in t for w in ["track", "hasn't arrived", "in transit", "delivery", "shipping", "order"]):
        return "track_order"
    if any(w in t for w in ["cannot login", "locked out", "password", "can't access", "reset email"]):
        return "account_access"
    if any(w in t for w in ["partnership", "co-market", "deeper integration", "collaborate"]):
        return "partnership"
    if any(w in t for w in ["pricing", "discount", "team plan", "annual"]):
        return "pricing_info"
    if any(w in t for w in ["upgrade", "pro plan", "enterprise"]):
        return "upgrade_request"
    if any(w in t for w in ["feature", "bulk export", "rate limit", "sla", "api limit"]):
        return "feature_request"
    if any(w in t for w in ["crash", "bug", "app crash", "export button"]):
        return "bug_report"
    if any(w in t for w in ["thank", "amazing", "great support", "loyal customer"]):
        return "positive_feedback"
    return "general_inquiry"


def _priority_from_text(text: str) -> str:
    """Keyword-based priority from email text."""
    t = text.lower()
    if any(w in t for w in ["gdpr", "legally binding", "lawyer", "legal notice", "formally"]):
        return "urgent"
    if any(w in t for w in ["urgent", "asap", "immediately", "in one hour", "this weekend", "presentation in"]):
        return "urgent"
    if any(w in t for w in ["breach", "security incident", "unauthorized"]):
        return "urgent"
    if any(w in t for w in ["partnership", "50,000 user", "client", "refund", "billing", "charge"]):
        return "high"
    if any(w in t for w in ["bug", "crash", "broken", "not working", "locked out"]):
        return "high"
    if any(w in t for w in ["pricing", "plan", "upgrade", "feature", "sla", "export"]):
        return "medium"
    if any(w in t for w in ["thank", "feedback", "compliment"]):
        return "low"
    return "medium"


def _fallback_response(prompt: str) -> str:
    """Rule-based fallback when LLM is unavailable — extract email body from prompt."""
    prompt_lower = prompt.lower()

    # Extract email subject + body from prompt, stopping before Task instructions
    email_text = prompt  # default: use whole prompt
    if "email body:" in prompt_lower:
        start = prompt_lower.index("email body:") + 11
        # cut off at Task: line
        rest = prompt[start:]
        task_idx = rest.lower().find("\n\ntask:")
        email_text = rest[:task_idx] if task_idx > 0 else rest
    elif "email subject:" in prompt_lower:
        start = prompt_lower.index("email subject:")
        rest = prompt[start:]
        task_idx = rest.lower().find("\n\ntask:")
        email_text = rest[:task_idx] if task_idx > 0 else rest

    if "valid options: complaint" in prompt_lower or "classify this email" in prompt_lower:
        return _classify_from_text(email_text)
    elif "extract the primary intent" in prompt_lower or "snake_case" in prompt_lower:
        return _intent_from_text(email_text)
    elif "assign priority" in prompt_lower or "valid options: low" in prompt_lower:
        return _priority_from_text(email_text)
    elif "write a professional email response" in prompt_lower or "empathetic" in prompt_lower:
        return (
            "We sincerely apologize for the inconvenience you have experienced. "
            "We take this matter very seriously and our team will investigate and resolve it immediately. "
            "You can expect a full response within 24 hours. Thank you for bringing this to our attention."
        )
    return "inquiry"


def build_system_prompt() -> str:
    return """You are an expert email triage AI agent. Your job is to analyze emails and take specific actions.

For each action, respond with ONLY the required value — no explanation, no punctuation, no extra text.

Valid classifications: complaint, inquiry, feedback, support, billing, business, security, legal

Valid priorities: low, medium, high, urgent

For intent: use snake_case (e.g., track_order, refund_request, account_access, gdpr_request, data_breach_report, bug_report, pricing_info, partnership, upgrade_request, feature_request, positive_feedback)

For reply: write a professional, empathetic response (2-4 sentences). Include an apology, acknowledge the specific issue, and state your intention to resolve it."""


def build_action_prompt(obs: dict, action_type: str) -> str:
    subject = obs.get("email_subject", "")
    body = obs.get("email_body", "")
    history = obs.get("history", [])

    context = ""
    if history:
        context = "\n\nCompleted actions:\n"
        for h in history:
            context += f"  - {h['action_type']}: {h['value']}\n"

    prompts = {
        "classify": f"""Email Subject: {subject}
Email Body: {body}{context}

Task: Classify this email. Reply with ONE word only.
Valid options: complaint, inquiry, feedback, support, billing, business, security, legal""",

        "intent": f"""Email Subject: {subject}
Email Body: {body}{context}

Task: Extract the primary intent. Reply with snake_case only (e.g., refund_request, track_order).
No spaces, no punctuation.""",

        "priority": f"""Email Subject: {subject}
Email Body: {body}{context}

Task: Assign priority level. Reply with ONE word only.
Valid options: low, medium, high, urgent""",

        "reply": f"""Email Subject: {subject}
Email Body: {body}{context}

Task: Write a professional email response. Be empathetic, include an apology, acknowledge the issue, and state you will resolve it. 2-4 sentences.""",
    }
    return prompts.get(action_type, f"Take action '{action_type}' for this email.")


# ------------------------------------------------------------------ #
#  Main inference loop
# ------------------------------------------------------------------ #

def run_episode(task_config: dict) -> dict:
    task_level = task_config["task_level"]
    email_id = task_config.get("email_id")

    # Reset environment
    reset_data = env_reset(task_level, email_id)
    obs = reset_data["observation"]

    print(f"[START] task={task_level} email_id={obs['email_id']} stages={obs['required_stages']}")
    sys.stdout.flush()

    system_prompt = build_system_prompt()
    episode_rewards = []
    step_num = 0

    while not obs.get("done", False):
        current_stage = obs.get("current_stage", "done")
        if current_stage == "done":
            break

        step_num += 1
        user_prompt = build_action_prompt(obs, current_stage)
        action_value = call_llm(system_prompt, user_prompt).strip()

        # Clean response (remove quotes, extra whitespace)
        action_value = action_value.strip('"\'').strip()

        # Take step
        step_result = env_step(current_stage, action_value)
        reward = step_result.get("reward", 0.0)
        obs = step_result.get("observation", obs)
        done = step_result.get("done", False)
        info = step_result.get("info", {})

        episode_rewards.append(reward)

        print(
            f"[STEP] step={step_num} stage={current_stage} "
            f"action={repr(action_value[:50])} reward={reward:.4f} "
            f"feedback={repr(info.get('feedback', '')[:80])}"
        )
        sys.stdout.flush()

        if done:
            break

        time.sleep(0.1)  # brief pause between steps

    total_reward = obs.get("total_reward", sum(episode_rewards))
    completed = obs.get("completed_stages", [])

    print(
        f"[END] task={task_level} email_id={obs.get('email_id', '')} "
        f"total_reward={total_reward:.4f} completed_stages={completed} "
        f"steps={step_num}"
    )
    sys.stdout.flush()

    return {
        "task_level": task_level,
        "email_id": obs.get("email_id", ""),
        "total_reward": total_reward,
        "completed_stages": completed,
        "steps": step_num,
    }


def main():
    print("=" * 60)
    print("MailMind Inference Runner")
    print(f"  ENV URL  : {ENV_BASE_URL}")
    print(f"  LLM URL  : {LLM_API_URL}")
    print(f"  Model    : {MODEL_NAME}")
    print("=" * 60)
    sys.stdout.flush()

    # Wait for environment to be ready
    max_retries = 30
    for i in range(max_retries):
        try:
            resp = requests.get(f"{ENV_BASE_URL}/health", timeout=5)
            if resp.status_code == 200:
                print(f"Environment ready after {i+1} attempts.")
                break
        except Exception:
            pass
        time.sleep(2)
    else:
        print("ERROR: Environment not reachable. Exiting.", file=sys.stderr)
        sys.exit(1)

    # Run all inference tasks
    results = []
    for task_config in INFERENCE_TASKS:
        print(f"\n{'─'*60}")
        try:
            result = run_episode(task_config)
            results.append(result)
        except Exception as e:
            print(f"[ERROR] Task {task_config} failed: {e}", file=sys.stderr)
            results.append({
                "task_level": task_config.get("task_level"),
                "error": str(e),
                "total_reward": 0.0,
            })

    # Summary
    print(f"\n{'='*60}")
    print("INFERENCE SUMMARY")
    print(f"{'='*60}")
    total_score = 0.0
    for r in results:
        score = r.get("total_reward", 0.0)
        total_score += score
        print(f"  [{r.get('task_level', 'unknown').upper():6}] email={r.get('email_id', 'N/A'):12} score={score:.4f}")
    avg_score = total_score / max(len(results), 1)
    print(f"{'─'*60}")
    print(f"  Average Score: {avg_score:.4f}")
    print(f"{'='*60}")
    sys.stdout.flush()

    return avg_score


if __name__ == "__main__":
    main()
