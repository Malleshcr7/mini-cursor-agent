"""Code-aware text chunker for codebase indexing.

Splits source code files into meaningful chunks for vector search.
Uses language-aware boundaries (functions, classes, blank lines) rather than
fixed character counts.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class CodeChunk:
    """A chunk of code with metadata for vector indexing."""
    text: str
    path: str  # relative path within project
    language: str
    start_line: int
    end_line: int
    chunk_index: int  # index within the file


# Target chunk size in characters (~200-400 tokens)
TARGET_CHUNK_SIZE = 1200
MAX_CHUNK_SIZE = 2000
OVERLAP_LINES = 3

# Patterns that indicate logical code boundaries
BOUNDARY_PATTERNS = {
    "python": [
        re.compile(r"^(class |def |async def )", re.MULTILINE),
        re.compile(r"^(# ──|# ==|# --)", re.MULTILINE),  # section comments
    ],
    "javascript": [
        re.compile(r"^(function |class |const \w+ = |export )", re.MULTILINE),
        re.compile(r"^(// ──|// ==|// --)", re.MULTILINE),
    ],
    "typescript": [
        re.compile(r"^(function |class |const \w+ = |export |interface |type )", re.MULTILINE),
    ],
}


def chunk_file(
    content: str,
    file_path: str,
    language: str,
) -> list[CodeChunk]:
    """Split a file's content into semantic chunks.

    Strategy:
    1. Try to split on language-aware boundaries (class/function definitions).
    2. Fall back to splitting on blank line groups.
    3. Last resort: split on fixed line count.

    Args:
        content: The file content string.
        file_path: Relative path for metadata.
        language: Programming language identifier.

    Returns:
        List of CodeChunk objects.
    """
    if not content.strip():
        return []

    lines = content.splitlines(keepends=True)

    # Small files → single chunk
    if len("".join(lines)) <= TARGET_CHUNK_SIZE:
        return [CodeChunk(
            text=content.strip(),
            path=file_path,
            language=language,
            start_line=1,
            end_line=len(lines),
            chunk_index=0,
        )]

    # Find logical boundaries
    boundaries = _find_boundaries(lines, language)

    # Build chunks from boundaries
    if boundaries:
        chunks = _build_chunks_from_boundaries(lines, boundaries, file_path, language)
    else:
        chunks = _build_chunks_by_size(lines, file_path, language)

    return chunks


def _find_boundaries(lines: list[str], language: str) -> list[int]:
    """Find line indices that represent logical code boundaries.

    Returns sorted list of 0-indexed line numbers where new sections begin.
    """
    boundaries = [0]  # always start at line 0
    patterns = BOUNDARY_PATTERNS.get(language, [])

    for i, line in enumerate(lines):
        # Check language-specific patterns
        for pattern in patterns:
            if pattern.match(line):
                if i not in boundaries:
                    boundaries.append(i)
                break

        # Universal: double blank lines indicate a section break
        if i >= 2 and not lines[i].strip() and not lines[i - 1].strip():
            next_line = i + 1
            if next_line < len(lines) and lines[next_line].strip():
                if next_line not in boundaries:
                    boundaries.append(next_line)

    return sorted(boundaries)


def _build_chunks_from_boundaries(
    lines: list[str],
    boundaries: list[int],
    file_path: str,
    language: str,
) -> list[CodeChunk]:
    """Build chunks using logical boundary points, merging small sections."""
    chunks = []
    current_start = boundaries[0]
    current_text = ""

    for i in range(len(boundaries)):
        start = boundaries[i]
        end = boundaries[i + 1] if i + 1 < len(boundaries) else len(lines)
        section = "".join(lines[start:end])

        # If adding this section exceeds max, flush current and start new
        if current_text and len(current_text) + len(section) > MAX_CHUNK_SIZE:
            chunks.append(CodeChunk(
                text=current_text.strip(),
                path=file_path,
                language=language,
                start_line=current_start + 1,
                end_line=start,
                chunk_index=len(chunks),
            ))
            # Overlap: include last few lines of previous chunk
            overlap_start = max(current_start, start - OVERLAP_LINES)
            current_text = "".join(lines[overlap_start:start]) + section
            current_start = overlap_start
        else:
            if not current_text:
                current_start = start
            current_text += section

    # Flush remaining
    if current_text.strip():
        chunks.append(CodeChunk(
            text=current_text.strip(),
            path=file_path,
            language=language,
            start_line=current_start + 1,
            end_line=len(lines),
            chunk_index=len(chunks),
        ))

    return chunks


def _build_chunks_by_size(
    lines: list[str],
    file_path: str,
    language: str,
) -> list[CodeChunk]:
    """Fallback: split into fixed-size chunks by character count."""
    chunks = []
    current_text = ""
    current_start = 0

    for i, line in enumerate(lines):
        current_text += line

        if len(current_text) >= TARGET_CHUNK_SIZE:
            chunks.append(CodeChunk(
                text=current_text.strip(),
                path=file_path,
                language=language,
                start_line=current_start + 1,
                end_line=i + 1,
                chunk_index=len(chunks),
            ))
            # Overlap
            overlap_start = max(0, i + 1 - OVERLAP_LINES)
            current_text = "".join(lines[overlap_start:i + 1])
            current_start = overlap_start

    if current_text.strip():
        chunks.append(CodeChunk(
            text=current_text.strip(),
            path=file_path,
            language=language,
            start_line=current_start + 1,
            end_line=len(lines),
            chunk_index=len(chunks),
        ))

    return chunks
