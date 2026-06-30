import pytest
from pathlib import Path
from app.utils.path_safety import resolve_safe_path, PathSecurityError
from app.utils.file_filters import should_ignore_dir, should_ignore_file, get_language
from app.indexing.chunker import chunk_file
from app.sandbox.allowed_commands import is_command_allowed
from app.utils.diff_utils import apply_edit, generate_unified_diff

def test_path_safety():
    base_dir = "/tmp/sandbox"
    # Safe path
    safe = resolve_safe_path(Path(base_dir), "src/main.py")
    assert safe == Path("/tmp/sandbox/src/main.py")
    
    # Path traversal block
    with pytest.raises(PathSecurityError):
        resolve_safe_path(Path(base_dir), "../../../etc/passwd")

def test_file_filters():
    assert should_ignore_dir("node_modules") is True
    assert should_ignore_file(Path("package-lock.json")) is True
    assert should_ignore_file(Path("src/main.py")) is False
    
    assert get_language("main.py") == "python"
    assert get_language("app.tsx") == "typescriptreact"
    assert get_language("styles.css") == "css"

def test_chunker():
    code = """def add(a, b):
    # This is a comment
    return a + b

def sub(a, b):
    return a - b
"""
    chunks = chunk_file(code, "math.py", "python")
    assert len(chunks) >= 1
    assert "add" in chunks[0].text

def test_allowed_commands():
    # Allowed
    allowed, _ = is_command_allowed("pytest")
    assert allowed is True
    
    allowed, _ = is_command_allowed("python -m unittest")
    assert allowed is True
    
    # Blocked
    allowed, reason = is_command_allowed("rm -rf /")
    assert allowed is False
    assert "rm" in reason or "pattern" in reason
    
    allowed, reason = is_command_allowed("sudo apt update")
    assert allowed is False
    assert "sudo" in reason

def test_diff_utils():
    old = "line 1\nline 2\nline 3\n"
    new = "line 1\nline 2 modified\nline 3\n"
    
    diff = generate_unified_diff(old, new, "test.txt")
    assert "+line 2 modified" in diff
    assert "-line 2" in diff
    
    applied = apply_edit(old, "line 2\n", "line 2 modified\n")
    assert applied == new
    
    # Conflict test
    assert apply_edit(old, "nonexistent\n", "new\n") is None

def test_coding_agent_initialization():
    from app.agent.coding_agent import CodingAgentManager
    from unittest.mock import MagicMock
    
    mock_chroma = MagicMock()
    manager = CodingAgentManager(chroma_client=mock_chroma)
    
    agent = manager.create_agent(
        project_id="test-proj",
        project_path="/tmp/test-proj",
        approval_store={}
    )
    
    assert agent.name == "CodingAgent"
    assert len(agent.tools) == 5
    # Verify tools are indeed Tool instances and have expected names
    tool_names = [t.name for t in agent.tools]
    assert "tool_list_files" in tool_names
    assert "tool_read_file" in tool_names
    assert "tool_search_codebase" in tool_names
    assert "tool_propose_edit" in tool_names
    assert "tool_run_terminal" in tool_names

