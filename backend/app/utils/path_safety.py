"""Path safety utilities to prevent directory traversal and access to sensitive files."""

import os
from pathlib import Path

# Files that should never be readable/writable via the API
SENSITIVE_PATTERNS = {
    ".env",
    ".env.local",
    ".env.production",
    ".env.staging",
    ".git/config",
    "id_rsa",
    "id_ed25519",
    ".ssh",
    ".aws/credentials",
    ".npmrc",
    ".pypirc",
}

# Extensions to block outright
BLOCKED_EXTENSIONS = {
    ".exe", ".dll", ".so", ".dylib", ".bin",
    ".key", ".pem", ".p12", ".pfx",
}


class PathSecurityError(Exception):
    """Raised when a path operation violates security constraints."""
    pass


def resolve_safe_path(project_root: Path, relative_path: str) -> Path:
    """Resolve a relative path within a project root, preventing traversal.

    Args:
        project_root: Absolute path to the project root directory.
        relative_path: User-supplied relative path.

    Returns:
        Resolved absolute path guaranteed to be under project_root.

    Raises:
        PathSecurityError: If the path escapes the project root or is blocked.
    """
    # Normalize and resolve
    project_root = project_root.resolve()
    target = (project_root / relative_path).resolve()

    # Check containment
    try:
        target.relative_to(project_root)
    except ValueError:
        raise PathSecurityError(
            f"Path traversal detected: '{relative_path}' escapes project root"
        )

    # Check sensitive patterns
    rel_str = str(target.relative_to(project_root))
    for pattern in SENSITIVE_PATTERNS:
        if pattern in rel_str or rel_str.endswith(pattern):
            raise PathSecurityError(
                f"Access to sensitive file blocked: '{rel_str}'"
            )

    # Check blocked extensions
    if target.suffix.lower() in BLOCKED_EXTENSIONS:
        raise PathSecurityError(
            f"Blocked file extension: '{target.suffix}'"
        )

    return target


def validate_file_size(file_path: Path, max_kb: int = 500) -> None:
    """Ensure a file is within size limits.

    Args:
        file_path: Path to the file.
        max_kb: Maximum allowed file size in kilobytes.

    Raises:
        PathSecurityError: If the file exceeds size limits.
    """
    if file_path.exists():
        size_kb = file_path.stat().st_size / 1024
        if size_kb > max_kb:
            raise PathSecurityError(
                f"File too large: {size_kb:.1f}KB exceeds {max_kb}KB limit"
            )


def is_text_file(file_path: Path) -> bool:
    """Heuristic check if a file is likely text (not binary).

    Reads first 8KB and checks for null bytes.
    """
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(8192)
            return b"\x00" not in chunk
    except (OSError, IOError):
        return False
