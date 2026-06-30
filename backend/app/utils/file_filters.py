"""File filtering utilities — patterns and rules for ignoring non-essential files."""

import fnmatch
from pathlib import Path

# Directories to always skip during tree/index operations
IGNORED_DIRS = {
    ".git",
    ".svn",
    ".hg",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".next",
    "dist",
    "build",
    ".venv",
    "venv",
    "env",
    ".tox",
    ".eggs",
    "*.egg-info",
    ".idea",
    ".vscode",
    ".DS_Store",
    "coverage",
    ".coverage",
    "htmlcov",
}

# File extensions to include for indexing (code & docs only)
INDEXABLE_EXTENSIONS = {
    # Python
    ".py", ".pyi",
    # JavaScript / TypeScript
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    # Web
    ".html", ".css", ".scss", ".less",
    # Config
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    # Docs
    ".md", ".rst", ".txt",
    # Shell
    ".sh", ".bash", ".zsh",
    # Other
    ".sql", ".graphql", ".proto",
    ".dockerfile", ".dockerignore",
    ".env.example",
    # Go / Rust / Java etc (for generality)
    ".go", ".rs", ".java", ".kt", ".swift", ".c", ".cpp", ".h", ".hpp",
    ".rb", ".php",
}

# Max individual file size to index (in bytes)
MAX_INDEXABLE_FILE_SIZE = 500 * 1024  # 500 KB


def should_ignore_dir(dir_name: str) -> bool:
    """Check if a directory should be skipped."""
    return dir_name in IGNORED_DIRS or dir_name.startswith(".")


def should_ignore_file(file_path: Path) -> bool:
    """Check if a file should be ignored for tree listing."""
    name = file_path.name

    # Skip hidden files
    if name.startswith(".") and name not in {".env.example", ".gitignore", ".dockerignore"}:
        return True

    # Skip lock files
    if name in {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock"}:
        return True

    return False


def is_indexable(file_path: Path) -> bool:
    """Check if a file should be indexed for code search.

    Returns True if the file has an indexable extension and is under the size limit.
    """
    if file_path.suffix.lower() not in INDEXABLE_EXTENSIONS:
        return False

    if not file_path.exists():
        return False

    if file_path.stat().st_size > MAX_INDEXABLE_FILE_SIZE:
        return False

    return True


def get_language(file_path: str | Path) -> str:
    """Map file extension to Monaco Editor language identifier."""
    ext_map = {
        ".py": "python", ".pyi": "python",
        ".js": "javascript", ".jsx": "javascript",
        ".ts": "typescript", ".tsx": "typescriptreact",
        ".mjs": "javascript", ".cjs": "javascript",
        ".html": "html", ".htm": "html",
        ".css": "css", ".scss": "scss", ".less": "less",
        ".json": "json",
        ".yaml": "yaml", ".yml": "yaml",
        ".toml": "toml",
        ".md": "markdown", ".rst": "restructuredtext",
        ".sh": "shell", ".bash": "shell", ".zsh": "shell",
        ".sql": "sql",
        ".xml": "xml",
        ".go": "go",
        ".rs": "rust",
        ".java": "java",
        ".kt": "kotlin",
        ".c": "c", ".cpp": "cpp", ".h": "c", ".hpp": "cpp",
        ".rb": "ruby",
        ".php": "php",
        ".swift": "swift",
        ".r": "r",
        ".dockerfile": "dockerfile",
    }
    suffix = Path(file_path).suffix.lower()
    return ext_map.get(suffix, "plaintext")


def walk_project(project_root: Path) -> list[Path]:
    """Walk a project directory tree, respecting ignore rules.

    Returns a sorted list of file paths relative to project_root.
    """
    files = []
    for item in sorted(project_root.rglob("*")):
        # Skip ignored directories
        skip = False
        for part in item.relative_to(project_root).parts:
            if should_ignore_dir(part):
                skip = True
                break
        if skip:
            continue

        if item.is_file() and not should_ignore_file(item):
            files.append(item.relative_to(project_root))

    return files
