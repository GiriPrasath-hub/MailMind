"""
Step-wise reward system for MailMind environment.
Rewards are additive across stages.
"""
from typing import Tuple, Dict, Any
from env.grader import (
    grade_classification, grade_intent,
    grade_priority, grade_response
)
from env.models import ActionType


# Stage weights — must sum to 1.0
STAGE_WEIGHTS = {
    ActionType.CLASSIFY: 0.25,
    ActionType.INTENT: 0.25,
    ActionType.PRIORITY: 0.20,
    ActionType.REPLY: 0.30,
}

# Penalty constants
PENALTY_WRONG_STAGE = -0.10
PENALTY_REPEATED_ACTION = -0.05
PENALTY_INVALID_VALUE = -0.05


def compute_reward(
    action_type: ActionType,
    action_value: str,
    email_data: dict,
    completed_stages: list,
    current_stage: str,
    history: list,
) -> Tuple[float, Dict[str, Any]]:
    """
    Compute reward for a given action.

    Returns:
        (reward_score, info_dict) where reward_score is in [-0.15, 0.30]
        Info contains breakdown, feedback, and penalty flags.
    """
    info: Dict[str, Any] = {
        "breakdown": {},
        "feedback": "",
        "penalty": None,
        "graded_score": 0.0,
        "weighted_reward": 0.0,
    }

    # Check wrong stage action
    if action_type.value != current_stage and current_stage != "done":
        info["penalty"] = "wrong_stage"
        info["feedback"] = f"Wrong stage: expected '{current_stage}', got '{action_type.value}'"
        return PENALTY_WRONG_STAGE, info

    # Check repeated action
    already_done = [h for h in history if h.action_type == action_type.value]
    if already_done:
        info["penalty"] = "repeated_action"
        info["feedback"] = f"Action '{action_type.value}' already completed in this episode"
        return PENALTY_REPEATED_ACTION, info

    # Grade the action
    if action_type == ActionType.CLASSIFY:
        score, feedback = grade_classification(
            action_value, email_data.get("expected_classification", "")
        )
        info["graded_score"] = score
        info["feedback"] = feedback
        info["breakdown"] = {"classification_match": score}

    elif action_type == ActionType.INTENT:
        score, feedback = grade_intent(
            action_value, email_data.get("expected_intent", "")
        )
        info["graded_score"] = score
        info["feedback"] = feedback
        info["breakdown"] = {"intent_match": score}

    elif action_type == ActionType.PRIORITY:
        score, feedback = grade_priority(
            action_value, email_data.get("expected_priority", "")
        )
        info["graded_score"] = score
        info["feedback"] = feedback
        info["breakdown"] = {"priority_match": score}

    elif action_type == ActionType.REPLY:
        score, breakdown, feedback = grade_response(
            action_value,
            email_data.get("expected_response_keywords", []),
            email_data.get("body", ""),
        )
        info["graded_score"] = score
        info["feedback"] = feedback
        info["breakdown"] = breakdown

    else:
        info["penalty"] = "invalid_action_type"
        info["feedback"] = f"Unknown action type: {action_type}"
        return PENALTY_INVALID_VALUE, info

    # Apply stage weight
    weight = STAGE_WEIGHTS.get(action_type, 0.25)
    weighted_reward = score * weight
    info["weighted_reward"] = weighted_reward

    info["final_reward"] = weighted_reward
    return weighted_reward, info
