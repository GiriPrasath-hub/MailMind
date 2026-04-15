"""
MailMind Email Environment — core RL environment logic.
Handles episode lifecycle: reset -> step -> done.
"""
import uuid
from typing import Optional, Dict, Any

from env.models import (
    Observation, Action, StepResult, StageType,
    HistoryEntry, ActionType
)
from env.task_manager import TaskManager
from env.reward_system import compute_reward


class EmailEnv:
    """
    OpenEnv-compatible email triage environment.

    State machine:
        reset() -> classify -> [intent -> priority -> reply] -> done

    Task levels:
        easy   : classify only
        medium : classify + intent + priority
        hard   : full pipeline including response generation
    """

    def __init__(self):
        self.task_manager = TaskManager()
        self._current_email: Optional[Dict[str, Any]] = None
        self._required_stages: list = []
        self._completed_stages: list = []
        self._history: list = []
        self._stage_index: int = 0
        self._total_reward: float = 0.0
        self._step_count: int = 0
        self._max_steps: int = 6
        self._done: bool = True
        self._task_level: str = "medium"
        self._episode_id: str = ""

    # ------------------------------------------------------------------ #
    #  PUBLIC API
    # ------------------------------------------------------------------ #

    def reset(
        self,
        task_level: str = "medium",
        email_id: Optional[str] = None,
        seed: Optional[int] = None
    ) -> Observation:
        """
        Start a new episode.
        If email_id is given, loads that specific email and auto-detects its task_level.
        """
        # get_email now returns (email_dict, resolved_task_level)
        email, resolved_level = self.task_manager.get_email(task_level, email_id, seed)

        self._task_level = resolved_level
        self._current_email = email
        self._required_stages = self.task_manager.get_required_stages(resolved_level)
        self._max_steps = self.task_manager.get_max_steps(resolved_level)
        self._completed_stages = []
        self._history = []
        self._stage_index = 0
        self._total_reward = 0.0
        self._step_count = 0
        self._done = False
        self._episode_id = str(uuid.uuid4())[:8]

        return self._build_observation()

    def step(self, action: Action) -> StepResult:
        """Execute one action and return (observation, reward, done, info)."""
        if self._done:
            return StepResult(
                observation=self._build_observation(),
                reward=0.0,
                done=True,
                info={"error": "Episode is already complete. Start a new episode first."}
            )

        self._step_count += 1
        current_stage = self._current_stage()

        reward, info = compute_reward(
            action_type=action.action_type,
            action_value=action.value,
            email_data=self._current_email,
            completed_stages=self._completed_stages,
            current_stage=current_stage.value if current_stage else "done",
            history=self._history,
        )

        self._total_reward += reward

        entry = HistoryEntry(
            step=self._step_count,
            action_type=action.action_type.value,
            value=action.value,
            score=info.get("graded_score", 0.0),
            feedback=info.get("feedback", ""),
            reason=info.get("feedback", ""),
        )
        self._history.append(entry)

        no_penalty = not info.get("penalty")
        if no_penalty and action.action_type.value == (current_stage.value if current_stage else ""):
            self._completed_stages.append(action.action_type.value)
            self._stage_index += 1

        all_stages_complete = self._stage_index >= len(self._required_stages)
        max_steps_reached = self._step_count >= self._max_steps

        if all_stages_complete or max_steps_reached:
            self._done = True

        obs = self._build_observation()
        return StepResult(
            observation=obs,
            reward=reward,
            done=self._done,
            info=info,
        )

    def get_state(self) -> Observation:
        """Return current observation without stepping."""
        return self._build_observation()

    # ------------------------------------------------------------------ #
    #  PRIVATE HELPERS
    # ------------------------------------------------------------------ #

    def _current_stage(self) -> Optional[StageType]:
        if self._stage_index < len(self._required_stages):
            return self._required_stages[self._stage_index]
        return None

    def _build_observation(self) -> Observation:
        current_stage = self._current_stage()
        stage_val = current_stage if current_stage else StageType.DONE
        email = self._current_email or {}

        return Observation(
            email_id=email.get("id", ""),
            email_subject=email.get("subject", ""),
            email_body=email.get("body", ""),
            current_stage=stage_val,
            required_stages=self._required_stages,
            completed_stages=self._completed_stages,
            history=self._history,
            total_reward=round(self._total_reward, 4),
            step_count=self._step_count,
            max_steps=self._max_steps,
            task_level=self._task_level,
            done=self._done,
        )
