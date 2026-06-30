"""Terminal API routes — command execution endpoint."""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.sandbox.allowed_commands import is_command_allowed
from app.sandbox.docker_runner import DockerRunner

logger = logging.getLogger("mini-cursor.terminal")
router = APIRouter()

_docker_runner = DockerRunner()


class RunCommandRequest(BaseModel):
    """Request body for running a terminal command."""
    command: str = Field(..., min_length=1, max_length=2000)
    timeout: int = Field(default=30, ge=1, le=120)


class RunCommandResponse(BaseModel):
    """Response from terminal command execution."""
    command: str
    status: str
    exit_code: int
    stdout: str
    stderr: str


@router.post("/{project_id}/terminal/run", response_model=RunCommandResponse)
async def run_command(
    project_id: str,
    req: RunCommandRequest,
    request: Request,
):
    """Execute a command in the Docker sandbox.

    The command is validated against an allowlist before execution.
    Dangerous commands (rm -rf, sudo, etc.) are blocked.
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    # Validate command
    allowed, reason = is_command_allowed(req.command)
    if not allowed:
        raise HTTPException(403, f"Command blocked: {reason}")

    # Execute in sandbox
    result = await _docker_runner.run(
        project_path=record.local_path,
        command=req.command,
        timeout=req.timeout,
    )

    return RunCommandResponse(
        command=req.command,
        status=result["status"],
        exit_code=result["exit_code"],
        stdout=result["stdout"],
        stderr=result["stderr"],
    )
