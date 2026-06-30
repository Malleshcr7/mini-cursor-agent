"""Command allowlist and blocklist for the Docker sandbox.

Commands are validated before execution to prevent dangerous operations.
"""

import re
import shlex
from typing import Tuple


# Commands that are always allowed (exact match on first token)
ALLOWED_COMMANDS = {
    # File inspection (read-only)
    "ls", "cat", "head", "tail", "wc", "find", "tree", "file",
    "grep", "awk", "sed", "sort", "uniq", "diff",
    # Python
    "python", "python3", "pip", "pip3", "pytest", "mypy", "ruff", "black", "flake8",
    # Node.js
    "node", "npm", "npx", "yarn", "pnpm", "tsc", "eslint", "prettier",
    # Build/test
    "make", "cargo", "go", "rustc", "gcc", "g++", "javac", "java",
    # Version control (read-only)
    "git",
    # General
    "echo", "printf", "date", "which", "env", "pwd", "whoami",
    "mkdir", "touch", "cp", "mv",  # basic file ops
}

# Patterns that are ALWAYS blocked, regardless of command
BLOCKED_PATTERNS = [
    re.compile(r"\brm\s+(-[a-zA-Z]*r|-[a-zA-Z]*f|--recursive|--force)", re.IGNORECASE),
    re.compile(r"\brm\s+-rf\b"),
    re.compile(r"\bsudo\b"),
    re.compile(r"\bsu\b\s"),
    re.compile(r"\bchmod\b.*777"),
    re.compile(r"\bchown\b"),
    re.compile(r"\bdd\b\s+if="),
    re.compile(r"\bmkfs\b"),
    re.compile(r"\bformat\b"),
    re.compile(r"\bshutdown\b"),
    re.compile(r"\breboot\b"),
    re.compile(r"\bhalt\b"),
    re.compile(r"\bkill\b\s+-9"),
    re.compile(r"\bkillall\b"),
    re.compile(r"\bcurl\b.*\|.*\bsh\b"),   # pipe curl to shell
    re.compile(r"\bwget\b.*\|.*\bsh\b"),
    re.compile(r"\bnc\b\s+-[a-z]*l"),       # netcat listen
    re.compile(r"\biptables\b"),
    re.compile(r">\s*/dev/"),               # redirect to devices
    re.compile(r"\b/etc/passwd\b"),
    re.compile(r"\b/etc/shadow\b"),
    re.compile(r"&&\s*(sudo|rm\s+-rf|dd|mkfs)"),  # chained dangerous commands
]

# Git subcommands that are blocked (write operations)
BLOCKED_GIT_SUBCOMMANDS = {
    "push", "remote", "config", "credential",
}


def is_command_allowed(command: str) -> Tuple[bool, str]:
    """Check if a command is allowed to execute in the sandbox.

    Args:
        command: The full command string.

    Returns:
        Tuple of (is_allowed, reason).
    """
    if not command or not command.strip():
        return False, "Empty command"

    # Check blocked patterns first (highest priority)
    for pattern in BLOCKED_PATTERNS:
        if pattern.search(command):
            return False, f"Dangerous pattern detected: {pattern.pattern}"

    # Parse the base command
    try:
        parts = shlex.split(command)
    except ValueError:
        # If shlex can't parse, try simple split
        parts = command.split()

    if not parts:
        return False, "Empty command"

    base_cmd = parts[0].split("/")[-1]  # handle /usr/bin/python etc.

    # Check if base command is in allowlist
    if base_cmd not in ALLOWED_COMMANDS:
        return False, f"Command not in allowlist: '{base_cmd}'"

    # Special handling for git
    if base_cmd == "git" and len(parts) > 1:
        subcommand = parts[1]
        if subcommand in BLOCKED_GIT_SUBCOMMANDS:
            return False, f"Git subcommand blocked: '{subcommand}'"

    # Special handling for rm (allow only simple rm, not recursive/force)
    if base_cmd == "rm":
        return False, "rm command is not allowed. Use the file editor to delete files."

    return True, "Allowed"
