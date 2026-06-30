"""Chat API routes — agent interaction endpoints."""

import json
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from app.agent.coding_agent import CodingAgentManager
from app.storage.approval_store import ApprovalStore
from app.sandbox.docker_runner import DockerRunner

logger = logging.getLogger("mini-cursor.chat")
router = APIRouter()

# Global stores (initialized on first use)
_approval_store = ApprovalStore()
_docker_runner = DockerRunner()


# ── Request / Response Models ───────────────────────────────
class ChatRequest(BaseModel):
    """Request body for a chat message."""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_history: Optional[list[dict]] = None
    auto_accept: bool = False


class ChatResponse(BaseModel):
    """Response from the agent."""
    response: str
    pending_edits: list[dict] = []
    status: str = "success"


class EditActionRequest(BaseModel):
    """Request to approve or reject an edit."""
    action: str = Field(..., pattern="^(approve|reject)$")


class EditActionResponse(BaseModel):
    """Response after processing an edit action."""
    edit_id: str
    status: str
    message: str


# ── Routes ──────────────────────────────────────────────────
@router.post("/{project_id}/chat", response_model=ChatResponse)
async def chat(
    project_id: str,
    req: ChatRequest,
    request: Request,
):
    """Send a message to the coding agent.

    The agent can read files, search code, propose edits, and run commands.
    Proposed edits are returned as pending_edits for user approval.
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    project_path = record.local_path

    # Create agent manager with services
    agent_manager = CodingAgentManager(
        chroma_client=request.app.state.chroma_client,
        docker_runner=_docker_runner,
    )

    # Get project-scoped approval store
    approval_dict = _approval_store.get_store(project_id)
    approval_dict["_auto_accept"] = req.auto_accept

    # Create agent bound to this project
    agent = agent_manager.create_agent(
        project_id=project_id,
        project_path=project_path,
        approval_store=approval_dict,
    )

    # Run the agent
    result = await agent_manager.run_chat(
        agent=agent,
        message=req.message,
        conversation_history=req.conversation_history,
    )

    # Collect pending edits
    pending = _approval_store.get_pending(project_id)

    return ChatResponse(
        response=result.get("response", "No response from agent."),
        pending_edits=[p if isinstance(p, dict) else {} for p in pending],
        status=result.get("status", "success"),
    )


@router.get("/{project_id}/edits/pending")
async def get_pending_edits(project_id: str, request: Request):
    """Get all pending edit proposals for a project."""
    pending = _approval_store.get_pending(project_id)
    return {"project_id": project_id, "edits": pending}


@router.post(
    "/{project_id}/edits/{edit_id}",
    response_model=EditActionResponse,
)
async def process_edit(
    project_id: str,
    edit_id: str,
    req: EditActionRequest,
    request: Request,
):
    """Approve or reject a pending edit proposal.

    - approve: applies the code change to the file
    - reject: marks the edit as rejected
    """
    store = request.app.state.project_store
    record = store.get_project(project_id)
    if not record:
        raise HTTPException(404, f"Project not found: {project_id}")

    if req.action == "approve":
        result = _approval_store.apply_proposal(
            project_id, edit_id, Path(record.local_path)
        )
    else:
        result = _approval_store.reject_proposal(project_id, edit_id)

    if result["status"] == "error":
        raise HTTPException(404, result["message"])

    return EditActionResponse(
        edit_id=edit_id,
        status=result["status"],
        message=result["message"],
    )


# ── WebSocket for Streaming (V1 placeholder) ───────────────
@router.websocket("/{project_id}/ws")
async def websocket_chat(websocket: WebSocket, project_id: str):
    """WebSocket endpoint for streaming chat responses.

    V1 implementation: receives messages, runs agent, sends response.
    V2 will add true token-by-token streaming via Runner.run_streamed().
    """
    await websocket.accept()
    logger.info(f"WebSocket connected for project {project_id}")

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # Get project info
            # Note: accessing app state through websocket.app
            store = websocket.app.state.project_store
            record = store.get_project(project_id)

            if not record:
                await websocket.send_json({
                    "type": "error",
                    "content": f"Project not found: {project_id}",
                })
                continue

            agent_manager = CodingAgentManager(
                chroma_client=websocket.app.state.chroma_client,
                docker_runner=_docker_runner,
            )

            approval_dict = _approval_store.get_store(project_id)
            approval_dict["_auto_accept"] = message.get("auto_accept", False)
            agent = agent_manager.create_agent(
                project_id=project_id,
                project_path=record.local_path,
                approval_store=approval_dict,
            )

            # Send initial status
            await websocket.send_json({
                "type": "status",
                "content": "Initializing agent...",
            })

            try:
                # Run agent streamed
                stream = await agent_manager.run_chat_streamed(
                    agent=agent,
                    message=message.get("content", ""),
                    conversation_history=message.get("history"),
                )

                async for event in stream.stream_events():
                    if event.type == "raw_response_event":
                        data = event.data
                        if data.type == "response.output_text.delta":
                            await websocket.send_json({
                                "type": "delta",
                                "content": data.delta,
                            })
                        elif data.type == "response.reasoning_summary_text.delta":
                            await websocket.send_json({
                                "type": "reasoning_delta",
                                "content": data.delta,
                            })
                    elif event.type == "run_item_stream_event":
                        item = event.item
                        if event.name == "tool_called":
                            tool_name = item.raw_item.name
                            if tool_name.startswith("tool_"):
                                tool_name = tool_name[5:]
                            tool_name = tool_name.replace("_", " ").title()

                            await websocket.send_json({
                                "type": "tool_start",
                                "name": tool_name,
                                "arguments": item.raw_item.arguments,
                            })
                        elif event.name == "tool_output":
                            await websocket.send_json({
                                "type": "tool_end",
                                "output": str(item.output)[:1000],
                            })

                # Stream completed
                pending = _approval_store.get_pending(project_id)
                await websocket.send_json({
                    "type": "completed",
                    "content": stream.final_output,
                    "pending_edits": pending,
                })

            except Exception as stream_err:
                logger.error(f"Error during agent streaming: {stream_err}")
                await websocket.send_json({
                    "type": "error",
                    "content": f"Agent streaming failed: {str(stream_err)}",
                })

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for project {project_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({"type": "error", "content": str(e)})
        except Exception:
            pass
