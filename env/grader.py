"""
Deterministic graders for each action type.
All scores are in range [0.0, 1.0].
"""
from typing import Tuple, Dict, Any
import re


APOLOGY_WORDS = [
    "apologize", "apology", "sorry", "regret", "sincerely apologize",
    "deeply sorry", "we understand", "we're sorry", "we are sorry"
]

RESOLUTION_WORDS = [
    "resolve", "fix", "address", "solution", "help", "assist",
    "investigate", "look into", "handle", "take care", "ensure",
    "immediately", "priority", "escalate", "review"
]

ISSUE_MENTION_WORDS = [
    # these get filled dynamically from expected keywords
]


def grade_classification(predicted: str, expected: str) -> Tuple[float, str]:
    """Exact match classification grader."""
    predicted_clean = predicted.strip().lower()
    expected_clean = expected.strip().lower()

    if predicted_clean == expected_clean:
        return 1.0, f"Correct classification: '{predicted_clean}'"
    
    # Partial credit for close categories
    close_pairs = {
        ("complaint", "support"): 0.4,
        ("support", "complaint"): 0.4,
        ("inquiry", "business"): 0.3,
        ("business", "inquiry"): 0.3,
        ("billing", "complaint"): 0.3,
        ("complaint", "billing"): 0.3,
        ("security", "support"): 0.2,
        ("legal", "complaint"): 0.2,
    }
    partial = close_pairs.get((predicted_clean, expected_clean), 0.0)
    if partial > 0:
        return partial, f"Partial credit — predicted '{predicted_clean}', expected '{expected_clean}'"
    
    return 0.0, f"Wrong classification — predicted '{predicted_clean}', expected '{expected_clean}'"


def grade_intent(predicted: str, expected: str) -> Tuple[float, str]:
    """Exact match intent grader with partial credit for similar intents."""
    predicted_clean = predicted.strip().lower().replace(" ", "_").replace("-", "_")
    expected_clean = expected.strip().lower().replace(" ", "_").replace("-", "_")

    if predicted_clean == expected_clean:
        return 1.0, f"Correct intent: '{predicted_clean}'"

    # Check if predicted contains or is contained in expected
    if predicted_clean in expected_clean or expected_clean in predicted_clean:
        return 0.6, f"Partial intent match — predicted '{predicted_clean}', expected '{expected_clean}'"

    # Semantic grouping
    intent_groups = {
        "order_tracking": ["track_order", "shipping_status", "delivery_status", "order_status"],
        "account_issues": ["account_access", "login_issue", "password_reset", "locked_account"],
        "billing_issues": ["refund_request", "billing_dispute", "charge_dispute", "unauthorized_charge"],
        "feedback_pos": ["positive_feedback", "compliment", "praise", "thank_you"],
        "data_privacy": ["gdpr_request", "data_deletion", "privacy_request", "data_request"],
    }

    pred_group = None
    exp_group = None
    for group, members in intent_groups.items():
        if predicted_clean in members:
            pred_group = group
        if expected_clean in members:
            exp_group = group

    if pred_group and exp_group and pred_group == exp_group:
        return 0.5, f"Same intent group — predicted '{predicted_clean}', expected '{expected_clean}'"

    return 0.0, f"Wrong intent — predicted '{predicted_clean}', expected '{expected_clean}'"


def grade_priority(predicted: str, expected: str) -> Tuple[float, str]:
    """Priority grader with adjacency credit."""
    priority_order = ["low", "medium", "high", "urgent"]
    predicted_clean = predicted.strip().lower()
    expected_clean = expected.strip().lower()

    if predicted_clean == expected_clean:
        return 1.0, f"Correct priority: '{predicted_clean}'"

    if predicted_clean not in priority_order:
        return 0.0, f"Invalid priority value: '{predicted_clean}'"

    pred_idx = priority_order.index(predicted_clean)
    exp_idx = priority_order.index(expected_clean)
    diff = abs(pred_idx - exp_idx)

    if diff == 1:
        return 0.5, f"Adjacent priority — predicted '{predicted_clean}', expected '{expected_clean}'"
    
    return 0.0, f"Wrong priority — predicted '{predicted_clean}', expected '{expected_clean}'"


def grade_response(
    response: str,
    expected_keywords: list,
    email_body: str
) -> Tuple[float, Dict[str, float], str]:
    """
    Response grader with three dimensions:
    1. Apology presence (0.3 weight)
    2. Issue acknowledgment (0.3 weight)  
    3. Resolution intent (0.4 weight)
    """
    response_lower = response.lower()
    email_lower = email_body.lower()
    feedback_parts = []
    breakdown: Dict[str, float] = {}

    # 1. Apology check
    apology_score = 0.0
    for word in APOLOGY_WORDS:
        if word in response_lower:
            apology_score = 1.0
            break
    breakdown["apology"] = apology_score
    if apology_score:
        feedback_parts.append("✓ Contains apology")
    else:
        feedback_parts.append("✗ Missing apology/acknowledgment")

    # 2. Issue mention check (expected keywords)
    keyword_hits = 0
    keyword_total = max(len(expected_keywords), 1)
    matched_keywords = []
    for kw in expected_keywords:
        if kw.lower() in response_lower:
            keyword_hits += 1
            matched_keywords.append(kw)
    
    issue_score = min(keyword_hits / keyword_total, 1.0)
    breakdown["issue_mention"] = issue_score
    if matched_keywords:
        feedback_parts.append(f"✓ Keywords matched: {', '.join(matched_keywords)}")
    else:
        feedback_parts.append("✗ No expected keywords found")

    # 3. Resolution intent check
    resolution_score = 0.0
    for word in RESOLUTION_WORDS:
        if word in response_lower:
            resolution_score = 1.0
            break
    breakdown["resolution_intent"] = resolution_score
    if resolution_score:
        feedback_parts.append("✓ Contains resolution intent")
    else:
        feedback_parts.append("✗ Missing resolution language")

    # 4. Length adequacy (bonus)
    word_count = len(response.split())
    length_bonus = 0.0
    if word_count >= 30:
        length_bonus = 0.05
    if word_count >= 60:
        length_bonus = 0.1
    breakdown["length_bonus"] = length_bonus

    # Weighted final score
    final = (
        apology_score * 0.30 +
        issue_score * 0.35 +
        resolution_score * 0.25 +
        length_bonus * 1.0
    )
    final = min(final, 1.0)

    feedback = "; ".join(feedback_parts)
    return final, breakdown, feedback
