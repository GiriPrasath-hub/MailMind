"""
MailMind FastAPI Application
Exposes OpenEnv-compatible endpoints for the email triage RL environment.
"""
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from env.email_env import EmailEnv
from env.models import (
    Action, ResetRequest, ResetResponse,
    StepResult, Observation
)

# ------------------------------------------------------------------ #
#  App initialization
# ------------------------------------------------------------------ #

app = FastAPI(
    title="MailMind: AI Email Triage Environment",
    description="OpenEnv-compatible RL environment for email classification, intent extraction, priority assignment, and response generation.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared environment instance (single-session; stateless per call via request body)
env = EmailEnv()

# Serve frontend static files
frontend_dir = Path(__file__).parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


# ------------------------------------------------------------------ #
#  Routes
# ------------------------------------------------------------------ #

@app.get("/", include_in_schema=False)
async def root():
    """Serve the frontend UI."""
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return JSONResponse({"message": "MailMind API is running", "docs": "/docs"})


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "mailmind"}


@app.post("/reset", response_model=ResetResponse)
async def reset_environment(request: ResetRequest):
    """
    Reset the environment and start a new episode.

    - **task_level**: 'easy' | 'medium' | 'hard'
    - **email_id**: optional specific email to use
    """
    try:
        obs = env.reset(
            task_level=request.task_level or "medium",
            email_id=request.email_id,
        )
        return ResetResponse(
            observation=obs,
            task_level=obs.task_level,
            email_id=obs.email_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/step", response_model=StepResult)
async def step_environment(action: Action):
    """
    Take a step in the environment.

    - **action_type**: 'classify' | 'intent' | 'priority' | 'reply'
    - **value**: the action value (label, priority level, or response text)
    """
    try:
        result = env.step(action)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/state", response_model=Observation)
async def get_state():
    """Return the current environment state without taking a step."""
    try:
        return env.get_state()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tasks")
async def list_tasks():
    """List all available email tasks grouped by difficulty."""
    from env.task_manager import TaskManager
    tm = TaskManager()
    return {
        "easy": tm.list_emails_by_level("easy"),
        "medium": tm.list_emails_by_level("medium"),
        "hard": tm.list_emails_by_level("hard"),
    }


@app.get("/tasks/{task_level}")
async def list_tasks_by_level(task_level: str):
    """List email tasks for a specific difficulty level."""
    if task_level not in ["easy", "medium", "hard"]:
        raise HTTPException(status_code=400, detail="task_level must be 'easy', 'medium', or 'hard'")
    from env.task_manager import TaskManager
    tm = TaskManager()
    return tm.list_emails_by_level(task_level)


@app.get("/openenv.yaml", include_in_schema=False)
async def serve_openenv_yaml():
    """Serve the OpenEnv specification file."""
    yaml_path = Path(__file__).parent / "openenv.yaml"
    if yaml_path.exists():
        return FileResponse(str(yaml_path), media_type="application/x-yaml")
    raise HTTPException(status_code=404, detail="openenv.yaml not found")
