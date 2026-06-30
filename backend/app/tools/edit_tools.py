"""Edit proposal tool — creates pending edits for user review."""

import hashlib
import json
import uuid
from pathlib import Path
from typing import Optional

from app.utils.path_safety import resolve_safe_path, PathSecurityError


async def propose_edit(
    project_path: str,
    file_path: str,
    old_content: str,
    new_content: str,
    explanation: str,
    approval_store: dict,
) -> str:
    """Propose a code edit for user review and approval.

    The edit will be stored as 'pending' until the user approves or rejects it.
    Uses old_content matching to detect conflicts if the file changed since reading.

    Args:
        project_path: Absolute path to the project root.
        file_path: File path relative to the project root.
        old_content: The exact content to be replaced (must match current file content).
        new_content: The replacement content.
        explanation: Clear explanation of what this change does and why.
        approval_store: Dict reference to store pending edits.

    Returns:
        JSON string with the edit proposal ID and status.
    """
    root = Path(project_path)

    try:
        safe_path = resolve_safe_path(root, file_path)
    except PathSecurityError as e:
        return json.dumps({"error": str(e)})

    # Check if file exists (for new files, old_content should be empty)
    is_new_file = not safe_path.exists()

    if not is_new_file:
        try:
            current_content = safe_path.read_text(encoding="utf-8")
        except Exception as e:
            return json.dumps({"error": f"Cannot read file: {e}"})

        # Verify old_content matches
        if old_content and old_content not in current_content:
            return json.dumps({
                "error": "Conflict: old_content not found in current file. "
                         "The file may have changed. Re-read the file and try again.",
                "status": "conflict",
            })

    # Create edit proposal
    edit_id = uuid.uuid4().hex[:10]
    content_hash = hashlib.sha256(
        (old_content or "").encode("utf-8")
    ).hexdigest()[:16]

    proposal = {
        "id": edit_id,
        "file_path": file_path,
        "old_content": old_content,
        "new_content": new_content,
        "explanation": explanation,
        "old_content_hash": content_hash,
        "is_new_file": is_new_file,
        "status": "pending",
    }

    # Check if we should auto-accept
    auto_accept = approval_store.get("_auto_accept", False)
    if auto_accept:
        if is_new_file:
            safe_path.parent.mkdir(parents=True, exist_ok=True)
            safe_path.write_text(new_content, encoding="utf-8")
            proposal["status"] = "applied"
        else:
            from app.utils.diff_utils import apply_edit
            result = apply_edit(
                current_content,
                old_content,
                new_content,
            )
            if result is None:
                proposal["status"] = "conflict"
                return json.dumps({
                    "error": "Conflict: old_content not found in current file during auto-accept.",
                    "status": "conflict"
                })
            safe_path.write_text(result, encoding="utf-8")
            proposal["status"] = "applied"

    # Store in the approval store
    approval_store[edit_id] = proposal

    if auto_accept:
        return json.dumps({
            "status": "applied",
            "edit_id": edit_id,
            "message": f"Edit automatically accepted and applied to {file_path}.",
            "explanation": explanation,
            "is_new_file": is_new_file,
        }, indent=2)
    else:
        return json.dumps({
            "status": "pending",
            "edit_id": edit_id,
            "message": f"Edit proposed for {file_path}. Waiting for user approval.",
            "explanation": explanation,
            "is_new_file": is_new_file,
        }, indent=2)
