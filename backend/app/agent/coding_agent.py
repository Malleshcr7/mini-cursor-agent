"""Coding agent — OpenAI Agents SDK integration.

Creates and manages the AI coding assistant agent with tools
for file operations, code search, edit proposals, and terminal execution.
"""

import json
import logging
from pathlib import Path
from typing import Optional
from functools import partial

from agents import Agent, Runner, function_tool

from app.agent.prompts import CODING_AGENT_INSTRUCTIONS
from app.config import settings
from app.tools.file_tools import list_files, read_file
from app.tools.search_tools import search_codebase
from app.tools.edit_tools import propose_edit
from app.tools.terminal_tools import run_terminal

logger = logging.getLogger("mini-cursor.agent")


class CodingAgentManager:
    """Manages the coding agent lifecycle and tool binding.

    Each chat session gets tools bound to a specific project context
    (project_path, chroma_client, approval_store, docker_runner).
    """

    def __init__(self, chroma_client, docker_runner=None):
        self.chroma_client = chroma_client
        self.docker_runner = docker_runner

        # Configure default client for OpenAI Agents SDK
        import agents
        from openai import AsyncOpenAI

        # Disable tracing upload to avoid API key errors with local/custom models
        agents.set_tracing_disabled(True)

        if settings.llm_provider == "ollama" or settings.llm_base_url:
            base_url = settings.llm_base_url or "http://localhost:11434/v1"
            api_key = settings.llm_api_key or "ollama"
            logger.info(f"Configuring agents SDK to use custom LLM: base_url={base_url}, model={settings.default_model}")
            client = AsyncOpenAI(base_url=base_url, api_key=api_key)
            agents.set_default_openai_client(client, use_for_tracing=False)

    def _create_bound_tools(
        self,
        project_id: str,
        project_path: str,
        approval_store: dict,
    ) -> list:
        """Create tool functions bound to a specific project context.

        The OpenAI Agents SDK auto-generates schemas from type hints + docstrings,
        so we create wrapper functions with the correct signatures.
        """

        async def tool_list_files(directory: str = "") -> str:
            """List files and folders in the project directory.

            Args:
                directory: Subdirectory path relative to project root. Leave empty for root.
            """
            return await list_files(project_path, directory)

        async def tool_read_file(file_path: str) -> str:
            """Read the contents of a file from the project.

            Args:
                file_path: File path relative to the project root.
            """
            return await read_file(project_path, file_path)

        async def tool_search_codebase(query: str, top_k: int = 5) -> str:
            """Search the indexed codebase for code relevant to a query.

            Args:
                query: Natural language description of what you're looking for.
                top_k: Number of results to return (1-10).
            """
            return await search_codebase(project_id, query, self.chroma_client, top_k)

        async def tool_propose_edit(
            file_path: str,
            old_content: str,
            new_content: str,
            explanation: str,
        ) -> str:
            """Propose a code edit for user review.

            The edit will be shown as a diff for the user to approve or reject.

            Args:
                file_path: File path relative to the project root.
                old_content: The exact text to be replaced (must match current file).
                new_content: The replacement text.
                explanation: Clear explanation of what this change does and why.
            """
            return await propose_edit(
                project_path, file_path, old_content, new_content,
                explanation, approval_store
            )

        async def tool_run_terminal(command: str) -> str:
            """Execute a shell command in a sandboxed environment.

            Only safe commands are allowed (ls, cat, python, npm, pip, git status, etc).
            Dangerous commands (rm -rf, sudo, etc) are blocked.

            Args:
                command: The shell command to execute.
            """
            return await run_terminal(command, project_path, self.docker_runner)

        return [
            function_tool(tool_list_files),
            function_tool(tool_read_file),
            function_tool(tool_search_codebase),
            function_tool(tool_propose_edit),
            function_tool(tool_run_terminal),
        ]

    def create_agent(
        self,
        project_id: str,
        project_path: str,
        approval_store: dict,
    ) -> Agent:
        """Create an Agent instance bound to a specific project.

        Args:
            project_id: The project identifier.
            project_path: Absolute path to the project directory.
            approval_store: Shared dict for storing pending edit proposals.

        Returns:
            An OpenAI Agents SDK Agent instance ready to run.
        """
        tools = self._create_bound_tools(project_id, project_path, approval_store)

        agent = Agent(
            name="CodingAgent",
            instructions=CODING_AGENT_INSTRUCTIONS,
            model=settings.default_model,
            tools=tools,
        )

        logger.info(
            f"Created agent for project {project_id} "
            f"with {len(tools)} tools, model={settings.default_model}"
        )
        return agent

    async def run_chat(
        self,
        agent: Agent,
        message: str,
        conversation_history: Optional[list] = None,
    ) -> dict:
        """Run a single chat turn with the agent.

        Args:
            agent: The Agent instance to use.
            message: The user's message.
            conversation_history: Optional list of previous messages.

        Returns:
            Dict with agent response and any pending edits.
        """
        try:
            input_messages = []

            # Add conversation history if provided
            if conversation_history:
                input_messages.extend(conversation_history)

            # Add current user message
            input_messages.append({"role": "user", "content": message})

            result = await Runner.run(
                agent,
                input=input_messages,
            )

            return {
                "response": result.final_output,
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Agent run failed: {e}")
            return {
                "response": f"I encountered an error: {str(e)}",
                "status": "error",
            }

    async def run_chat_streamed(
        self,
        agent: Agent,
        message: str,
        conversation_history: Optional[list] = None,
    ):
        """Run a chat turn in streaming mode.

        Args:
            agent: The Agent instance to use.
            message: The user's message.
            conversation_history: Optional list of previous messages.

        Returns:
            RunResultStreaming from Runner.run_streamed
        """
        input_messages = []
        if conversation_history:
            input_messages.extend(conversation_history)
        input_messages.append({"role": "user", "content": message})

        return Runner.run_streamed(
            agent,
            input=input_messages,
        )

