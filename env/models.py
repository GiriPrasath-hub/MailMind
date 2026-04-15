from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any, Dict
from enum import Enum


class ActionType(str, Enum):
    CLASSIFY = "classify"
    INTENT = "intent"
    PRIORITY = "priority"
    REPLY = "reply"


class StageType(str, Enum):
    CLASSIFY = "classify"
    INTENT = "intent"
    PRIORITY = "priority"
    REPLY = "reply"
    DONE = "done"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Classification(str, Enum):
    COMPLAINT = "complaint"
    INQUIRY = "inquiry"
    FEEDBACK = "feedback"
    SUPPORT = "support"
    BILLING = "billing"
    BUSINESS = "business"
    SECURITY = "security"
    LEGAL = "legal"


class HistoryEntry(BaseModel):
    step: int
    action_type: str
    value: str
    score: float
    feedback: str
    reason: Optional[str] = None

class Observation(BaseModel):
    email_id: str
    email_subject: str
    email_body: str
    current_stage: StageType
    required_stages: List[StageType]
    completed_stages: List[str]
    history: List[HistoryEntry]
    total_reward: float
    step_count: int
    max_steps: int
    task_level: str
    done: bool


class Action(BaseModel):
    action_type: ActionType
    value: str = Field(..., description="The action value — classification label, intent, priority level, or reply text")


class StepResult(BaseModel):
    observation: Observation
    reward: float
    done: bool
    info: Dict[str, Any]


class ResetRequest(BaseModel):
    task_level: Optional[Literal["easy", "medium", "hard"]] = "medium"
    email_id: Optional[str] = None


class ResetResponse(BaseModel):
    observation: Observation
    task_level: str
    email_id: str


class Reward(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0)
    breakdown: Dict[str, float]
    feedback: str
