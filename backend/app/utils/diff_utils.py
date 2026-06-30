"""Diff and hash utilities for the edit approval system."""

import difflib
import hashlib
from typing import Optional


def compute_hash(content: str) -> str:
    """Compute a SHA-256 hash of content (truncated to 16 chars).

    Used for conflict detection in the edit approval flow.
    """
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


def generate_unified_diff(
    old_content: str,
    new_content: str,
    file_path: str = "file",
    context_lines: int = 3,
) -> str:
    """Generate a unified diff between old and new content.

    Args:
        old_content: Original file content.
        new_content: Modified file content.
        file_path: File path for diff header.
        context_lines: Number of context lines around changes.

    Returns:
        Unified diff string.
    """
    old_lines = old_content.splitlines(keepends=True)
    new_lines = new_content.splitlines(keepends=True)

    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=f"a/{file_path}",
        tofile=f"b/{file_path}",
        n=context_lines,
    )

    return "".join(diff)


def apply_edit(
    current_content: str,
    old_content: str,
    new_content: str,
) -> Optional[str]:
    """Apply an edit by replacing old_content with new_content in the file.

    Args:
        current_content: Current file content.
        old_content: Content to find and replace.
        new_content: Replacement content.

    Returns:
        Updated content, or None if old_content not found (conflict).
    """
    if not old_content:
        # New file or appending
        return new_content

    if old_content not in current_content:
        return None  # Conflict

    # Replace first occurrence only
    return current_content.replace(old_content, new_content, 1)
