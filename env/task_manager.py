"""
Task manager — loads email tasks and selects them by difficulty level.
"""
import json
import random
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

from env.models import StageType


TASK_STAGE_MAP = {
    "easy": [StageType.CLASSIFY],
    "medium": [StageType.CLASSIFY, StageType.INTENT, StageType.PRIORITY],
    "hard": [StageType.CLASSIFY, StageType.INTENT, StageType.PRIORITY, StageType.REPLY],
}

MAX_STEPS_MAP = {
    "easy": 3,
    "medium": 6,
    "hard": 8,
}


class TaskManager:
    def __init__(self, data_path: Optional[str] = None):
        if data_path is None:
            data_path = Path(__file__).parent.parent / "data" / "emails.json"
        with open(data_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.emails: List[Dict[str, Any]] = raw

    def get_email(
        self,
        task_level: str = "medium",
        email_id: Optional[str] = None,
        seed: Optional[int] = None
    ) -> Tuple[Dict[str, Any], str]:
        """
        Return (email_dict, resolved_task_level).

        If email_id is provided:
          - Search ALL emails regardless of task_level
          - Return the email with its own task_level (ignores the requested level)
          - Raises ValueError with a clear message if not found

        If no email_id:
          - Pick a random email from the requested task_level pool
        """
        if email_id:
            email_id = email_id.strip()
            # Search across every email regardless of difficulty
            found = next(
                (e for e in self.emails if e["id"].strip().lower() == email_id.lower()),
                None
            )
            if not found:
                valid_ids = [e["id"] for e in self.emails]
                raise ValueError(
                    f"Email ID '{email_id}' not found. "
                    f"Valid IDs are: {', '.join(valid_ids)}"
                )
            # Use the email's own task_level so stages always match
            resolved_level = found.get("task_level", task_level)
            return found, resolved_level

        # Random pick from requested level
        candidates = [e for e in self.emails if e.get("task_level") == task_level]
        if not candidates:
            # fallback: pick from all
            candidates = self.emails
        if seed is not None:
            random.seed(seed)
        chosen = random.choice(candidates)
        return chosen, chosen.get("task_level", task_level)

    def get_required_stages(self, task_level: str) -> List[StageType]:
        return TASK_STAGE_MAP.get(task_level, TASK_STAGE_MAP["medium"])

    def get_max_steps(self, task_level: str) -> int:
        return len(self.get_required_stages(task_level))

    def list_emails_by_level(self, task_level: str) -> List[Dict[str, Any]]:
        return [e for e in self.emails if e.get("task_level") == task_level]

    def list_all(self) -> List[Dict[str, Any]]:
        return self.emails
