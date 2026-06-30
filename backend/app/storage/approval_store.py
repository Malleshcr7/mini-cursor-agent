"""Edit approval store — manages pending, approved, and rejected edits."""

import logging
from typing import Optional
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.utils.diff_utils import compute_hash, apply_edit, generate_unified_diff

logger = logging.getLogger("mini-cursor.approvals")


@dataclass
class EditProposal:
    """A pending code edit proposal."""
    id: str
    file_path: str
    old_content: str
    new_content: str
    explanation: str
    old_content_hash: str
    is_new_file: bool
    status: str = "pending"  # pending, approved, rejected, applied, conflict
    created_at: str = ""
    diff: str = ""


class ApprovalStore:
    """In-memory store for edit proposals.

    For V1, this is an in-memory dict. Proposals are scoped per project session.
    A persistent store (SQLite) can be added in V2.
    """

    def __init__(self):
        # project_id -> {edit_id -> EditProposal}
        self._proposals: dict[str, dict[str, EditProposal]] = {}

    def get_store(self, project_id: str) -> dict:
        """Get the raw dict store for a project (used by agent tools)."""
        if project_id not in self._proposals:
            self._proposals[project_id] = {}
        return self._proposals[project_id]

    def get_pending(self, project_id: str) -> list[EditProposal]:
        """Get all pending edit proposals for a project."""
        store = self.get_store(project_id)
        return [p for p in store.values() if isinstance(p, dict) and p.get("status") == "pending"]

    def get_proposal(self, project_id: str, edit_id: str) -> Optional[dict]:
        """Get a specific edit proposal."""
        store = self.get_store(project_id)
        return store.get(edit_id)

    def apply_proposal(
        self,
        project_id: str,
        edit_id: str,
        project_root: Path,
    ) -> dict:
        """Apply an approved edit proposal to the actual file.

        Args:
            project_id: Project identifier.
            edit_id: Edit proposal ID.
            project_root: Absolute path to project root.

        Returns:
            Dict with status and message.
        """
        store = self.get_store(project_id)
        proposal = store.get(edit_id)

        if not proposal:
            return {"status": "error", "message": f"Proposal not found: {edit_id}"}

        if proposal.get("status") != "pending":
            return {"status": "error", "message": f"Proposal is not pending (status: {proposal['status']})"}

        file_path = project_root / proposal["file_path"]

        if proposal.get("is_new_file"):
            # Create new file
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(proposal["new_content"], encoding="utf-8")
            proposal["status"] = "applied"
            logger.info(f"Created new file: {proposal['file_path']}")
            return {"status": "applied", "message": f"Created new file: {proposal['file_path']}"}

        # Read current file
        if not file_path.exists():
            proposal["status"] = "conflict"
            return {"status": "conflict", "message": "File no longer exists"}

        current_content = file_path.read_text(encoding="utf-8")

        # Apply the edit
        result = apply_edit(
            current_content,
            proposal["old_content"],
            proposal["new_content"],
        )

        if result is None:
            proposal["status"] = "conflict"
            return {
                "status": "conflict",
                "message": "File has changed since the edit was proposed. The old content no longer matches.",
            }

        # Write the updated content
        file_path.write_text(result, encoding="utf-8")
        proposal["status"] = "applied"
        logger.info(f"Applied edit {edit_id} to {proposal['file_path']}")

        return {"status": "applied", "message": f"Edit applied to {proposal['file_path']}"}

    def reject_proposal(self, project_id: str, edit_id: str) -> dict:
        """Reject an edit proposal."""
        store = self.get_store(project_id)
        proposal = store.get(edit_id)

        if not proposal:
            return {"status": "error", "message": f"Proposal not found: {edit_id}"}

        proposal["status"] = "rejected"
        logger.info(f"Rejected edit {edit_id}")
        return {"status": "rejected", "message": f"Edit rejected: {edit_id}"}
