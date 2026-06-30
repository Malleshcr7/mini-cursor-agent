"""File operation tools for the coding agent."""

import json
from pathlib import Path

from app.config import settings
from app.utils.path_safety import resolve_safe_path, PathSecurityError, is_text_file
from app.utils.file_filters import walk_project, get_language


def _get_project_path(project_id: str) -> Path:
    """Resolve a project path from app state.

    Note: In the agent context, we store the project path in a context variable
    rather than accessing app state directly. This function is a placeholder
    that will be bound at runtime.
    """
    # This will be overridden when tools are created with context
    raise NotImplementedError("Project path must be set via context")


async def list_files(project_path: str, directory: str = "") -> str:
    """List files and folders in a project directory.

    Args:
        project_path: Absolute path to the project root.
        directory: Subdirectory path relative to project root. Defaults to root ("").

    Returns:
        JSON string with list of files and their types.
    """
    root = Path(project_path)
    if directory:
        try:
            target = resolve_safe_path(root, directory)
        except PathSecurityError as e:
            return json.dumps({"error": str(e)})
    else:
        target = root

    if not target.exists():
        return json.dumps({"error": f"Directory not found: {directory}"})

    entries = []
    for item in sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
        rel = str(item.relative_to(root))
        entries.append({
            "name": item.name,
            "path": rel,
            "type": "directory" if item.is_dir() else "file",
            "language": get_language(item) if item.is_file() else None,
        })

    return json.dumps({"directory": directory or "/", "entries": entries}, indent=2)


async def read_file(project_path: str, file_path: str) -> str:
    """Read the contents of a file from the project.

    Args:
        project_path: Absolute path to the project root.
        file_path: File path relative to the project root.

    Returns:
        JSON string with the file content, language, and line count.
    """
    root = Path(project_path)

    try:
        safe_path = resolve_safe_path(root, file_path)
    except PathSecurityError as e:
        return json.dumps({"error": str(e)})

    if not safe_path.exists():
        return json.dumps({"error": f"File not found: {file_path}"})

    if not safe_path.is_file():
        return json.dumps({"error": f"Not a file: {file_path}"})

    if not is_text_file(safe_path):
        return json.dumps({"error": f"Binary file, cannot read: {file_path}"})

    # Check file size (limit to 500KB for agent context)
    size_kb = safe_path.stat().st_size / 1024
    if size_kb > 500:
        return json.dumps({
            "error": f"File too large ({size_kb:.0f}KB). Read specific sections instead.",
            "size_kb": size_kb,
        })

    try:
        content = safe_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return json.dumps({"error": f"Failed to read file: {e}"})

    lines = content.splitlines()
    return json.dumps({
        "path": file_path,
        "language": get_language(file_path),
        "line_count": len(lines),
        "content": content,
    }, indent=2)
