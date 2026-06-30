"""Docker sandbox runner — executes commands in isolated containers."""

import asyncio
import logging
from typing import Optional

from app.config import settings

logger = logging.getLogger("mini-cursor.docker")


class DockerRunner:
    """Runs commands inside Docker containers with strict resource limits.

    Uses the Docker SDK to create ephemeral containers for each command,
    with network isolation, memory limits, and CPU quotas.
    """

    def __init__(self):
        self._client = None

    def _get_client(self):
        """Lazy-initialize the Docker client."""
        if self._client is None:
            try:
                import docker
                self._client = docker.from_env()
                # Verify connectivity
                self._client.ping()
                logger.info("Docker client connected")
            except Exception as e:
                logger.warning(f"Docker not available: {e}")
                self._client = None
        return self._client

    @property
    def is_available(self) -> bool:
        """Check if Docker is available."""
        client = self._get_client()
        if client is None:
            return False
        try:
            client.ping()
            return True
        except Exception:
            self._client = None
            return False

    async def run(
        self,
        project_path: str,
        command: str,
        timeout: Optional[int] = None,
    ) -> dict:
        """Execute a command in a sandboxed Docker container.

        Args:
            project_path: Host path to mount as /workspace.
            command: Shell command to execute.
            timeout: Timeout in seconds (defaults to settings value).

        Returns:
            Dict with status, exit_code, stdout, stderr.
        """
        client = self._get_client()
        if client is None:
            return {
                "status": "unavailable",
                "exit_code": -1,
                "stdout": "",
                "stderr": "Docker is not available. Please install and start Docker.",
            }

        timeout = timeout or settings.max_command_timeout_seconds
        loop = asyncio.get_event_loop()

        def _execute():
            try:
                output = client.containers.run(
                    image=settings.sandbox_image,
                    command=f"sh -c '{command}'",
                    volumes={
                        project_path: {"bind": "/workspace", "mode": "rw"},
                    },
                    working_dir="/workspace",
                    mem_limit="256m",
                    cpu_quota=50000,  # 50% of one CPU core
                    network_mode="none",
                    remove=True,
                    detach=False,
                    stdout=True,
                    stderr=True,
                    user="sandbox",
                )
                # output is bytes when detach=False
                return {
                    "status": "success",
                    "exit_code": 0,
                    "stdout": output.decode("utf-8", errors="replace"),
                    "stderr": "",
                }
            except Exception as e:
                # docker.errors.ContainerError has exit_status and stderr
                import docker.errors
                if isinstance(e, docker.errors.ContainerError):
                    return {
                        "status": "failed",
                        "exit_code": e.exit_status,
                        "stdout": "",
                        "stderr": e.stderr.decode("utf-8", errors="replace") if e.stderr else str(e),
                    }
                elif isinstance(e, docker.errors.ImageNotFound):
                    return {
                        "status": "error",
                        "exit_code": -1,
                        "stdout": "",
                        "stderr": f"Sandbox image not found: {settings.sandbox_image}. "
                                  f"Build it with: docker build -t {settings.sandbox_image} -f docker/sandbox.Dockerfile docker/",
                    }
                else:
                    return {
                        "status": "error",
                        "exit_code": -1,
                        "stdout": "",
                        "stderr": str(e),
                    }

        try:
            result = await asyncio.wait_for(
                loop.run_in_executor(None, _execute),
                timeout=timeout,
            )
            return result
        except asyncio.TimeoutError:
            logger.warning(f"Command timed out after {timeout}s: {command}")
            return {
                "status": "timeout",
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Command timed out after {timeout} seconds",
            }
