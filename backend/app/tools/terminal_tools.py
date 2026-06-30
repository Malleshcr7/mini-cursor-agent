"""Terminal execution tool — runs commands in Docker sandbox."""

import json

from app.sandbox.allowed_commands import is_command_allowed


async def run_terminal(
    command: str,
    project_path: str,
    docker_runner=None,
) -> str:
    """Execute a shell command in a sandboxed Docker container.

    The command is validated against an allowlist before execution.
    Runs in an isolated container with no network access and limited resources.

    Args:
        command: The shell command to execute.
        project_path: Absolute path to mount as /workspace in the container.
        docker_runner: The Docker runner instance for container execution.

    Returns:
        JSON string with command output (stdout, stderr, exit_code).
    """
    # Validate command against allowlist
    allowed, reason = is_command_allowed(command)
    if not allowed:
        return json.dumps({
            "error": f"Command blocked: {reason}",
            "command": command,
            "status": "blocked",
        })

    if docker_runner is None:
        return json.dumps({
            "error": "Docker sandbox not configured. Terminal not available.",
            "status": "unavailable",
        })

    try:
        result = await docker_runner.run(
            project_path=project_path,
            command=command,
        )
        return json.dumps({
            "command": command,
            "status": result.get("status", "unknown"),
            "exit_code": result.get("exit_code", -1),
            "stdout": result.get("stdout", "")[:5000],  # truncate long output
            "stderr": result.get("stderr", "")[:2000],
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "error": f"Execution failed: {str(e)}",
            "command": command,
            "status": "error",
        })
