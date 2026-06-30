# Mini Cursor-Like Coding Agent — Version 1 Documentation

## 1. Project Name

**Mini Cursor Agent V1**

A web-based AI coding assistant that can read a project, understand files, answer questions, propose code changes, edit files with user approval, and run safe commands inside a Docker sandbox.

This is not a full Cursor clone. This is the **first working version** of a Cursor-like agent for learning and internal use.

---

## 2. Goal of Version 1

The goal is to build a simple AI coding workspace with:

1. A browser-based code editor.
2. A chat panel where the user gives coding tasks.
3. An AI agent that can inspect project files.
4. Codebase search using embeddings.
5. File edit suggestions shown as diffs.
6. User approval before applying edits.
7. Terminal command execution inside Docker sandbox.
8. Project indexing for codebase understanding.

---

## 3. Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend API | FastAPI | REST APIs and WebSocket streaming |
| Frontend | React | Web app UI |
| Editor | Monaco Editor | Browser code editor similar to VS Code editor |
| Agent Framework | OpenAI Agents SDK | Agent loop, tools, structured execution |
| Codebase Indexing | LlamaIndex | Load, chunk, and retrieve project files |
| Vector Store | Chroma | Store embeddings for code search |
| Sandbox | Docker | Run code/tests safely in isolated containers |
| Database V1 | SQLite or JSON files | Store sessions, projects, messages, approvals |
| Auth V1 | Optional simple local auth | Can be skipped for local MVP |

---

## 4. High-Level Architecture

```text
User Browser
  |
  |-- React UI
  |     |-- File Tree
  |     |-- Monaco Editor
  |     |-- Chat Panel
  |     |-- Diff Viewer
  |     |-- Terminal Output Panel
  |
FastAPI Backend
  |
  |-- Project Manager
  |-- Agent Service
  |-- Tool Layer
  |     |-- read_file
  |     |-- write_file
  |     |-- propose_edit
  |     |-- search_codebase
  |     |-- run_terminal
  |     |-- list_files
  |
  |-- Indexing Service
  |     |-- LlamaIndex
  |     |-- Chroma
  |
  |-- Docker Sandbox
  |
Local Workspace
  |
  |-- Uploaded / selected user project files
```

---

## 5. Core User Flow

### Flow 1: Open Project

```text
User uploads or selects project folder
       ↓
Backend stores project in workspace/
       ↓
Backend scans files
       ↓
Frontend shows file tree
       ↓
User opens file in Monaco Editor
```

### Flow 2: Ask Agent a Question

```text
User: "Explain this project"
       ↓
Backend receives chat request
       ↓
Agent searches relevant code files
       ↓
Agent reads important files
       ↓
Agent responds with explanation
```

### Flow 3: Ask Agent to Change Code

```text
User: "Add login API"
       ↓
Agent searches project structure
       ↓
Agent reads relevant files
       ↓
Agent proposes code changes
       ↓
Frontend shows diff
       ↓
User accepts or rejects
       ↓
Backend applies accepted changes
```

### Flow 4: Run Tests

```text
User: "Run tests"
       ↓
Agent calls run_terminal tool
       ↓
Command runs inside Docker
       ↓
Terminal output returns to agent and UI
       ↓
Agent explains errors or success
```

---

## 6. What Version 1 Should Do

### Must-Have Features

| Feature | Description |
|---|---|
| Project file explorer | Show files and folders |
| File viewer/editor | Open and edit code in Monaco |
| Chat with agent | User can ask coding questions |
| Read file tool | Agent can read files |
| List files tool | Agent can inspect project structure |
| Search codebase tool | Agent can retrieve relevant code chunks |
| Propose edit tool | Agent can suggest changes without directly applying |
| Diff viewer | User sees added/removed lines |
| Apply edit button | User approves before saving |
| Docker command runner | Run limited safe commands |
| Index project button | Create vector index for project |

### Nice-to-Have Later

| Feature | Version |
|---|---|
| Git integration | V2 |
| Checkpoints / rollback | V2 |
| Multi-agent architecture | V2/V3 |
| Browser preview | V2 |
| Web search tool | V2 |
| Project rules file | V2 |
| Team collaboration | V3 |
| Cloud workspace | V3 |

---

## 7. What Version 1 Should Not Do

To keep the first version simple, do **not** build these immediately:

1. Full VS Code clone.
2. Full terminal access to host machine.
3. Direct file overwrite without approval.
4. Multi-user cloud deployment.
5. Real-time collaboration.
6. Complex plugin system.
7. Auto-run dangerous commands.
8. Production authentication and billing.

---

## 8. Recommended Folder Structure

```text
mini-cursor-agent/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   │
│   │   ├── api/
│   │   │   ├── projects.py
│   │   │   ├── files.py
│   │   │   ├── chat.py
│   │   │   ├── index.py
│   │   │   └── terminal.py
│   │   │
│   │   ├── agent/
│   │   │   ├── coding_agent.py
│   │   │   ├── prompts.py
│   │   │   └── schemas.py
│   │   │
│   │   ├── tools/
│   │   │   ├── file_tools.py
│   │   │   ├── search_tools.py
│   │   │   ├── edit_tools.py
│   │   │   └── terminal_tools.py
│   │   │
│   │   ├── indexing/
│   │   │   ├── indexer.py
│   │   │   ├── chunker.py
│   │   │   └── retriever.py
│   │   │
│   │   ├── sandbox/
│   │   │   ├── docker_runner.py
│   │   │   └── allowed_commands.py
│   │   │
│   │   ├── storage/
│   │   │   ├── project_store.py
│   │   │   ├── session_store.py
│   │   │   └── approval_store.py
│   │   │
│   │   └── utils/
│   │       ├── path_safety.py
│   │       ├── diff_utils.py
│   │       └── file_filters.py
│   │
│   ├── workspace/
│   │   └── projects/
│   │
│   ├── chroma_db/
│   │
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── components/
│   │   │   ├── FileTree.tsx
│   │   │   ├── EditorPanel.tsx
│   │   │   ├── ChatPanel.tsx
│   │   │   ├── DiffViewer.tsx
│   │   │   └── TerminalPanel.tsx
│   │   ├── pages/
│   │   │   └── WorkspacePage.tsx
│   │   └── types/
│   │       └── index.ts
│   │
│   ├── package.json
│   └── vite.config.ts
│
├── docker/
│   └── sandbox.Dockerfile
│
├── docs/
│   ├── PROJECT_DOCUMENTATION.md
│   ├── API_DOCUMENTATION.md
│   └── SECURITY.md
│
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 9. Backend Modules

### 9.1 FastAPI App

Main responsibilities:

1. Accept project upload or project path.
2. Serve file tree and file content.
3. Accept chat messages.
4. Run the coding agent.
5. Return agent response and proposed edits.
6. Apply approved changes.
7. Trigger indexing.
8. Run sandbox commands.

Example routes:

```text
GET    /health
POST   /projects
GET    /projects/{project_id}/tree
GET    /projects/{project_id}/files?path=
PUT    /projects/{project_id}/files
POST   /projects/{project_id}/index
POST   /projects/{project_id}/chat
POST   /projects/{project_id}/edits/apply
POST   /projects/{project_id}/terminal/run
```

---

## 10. Frontend Modules

### 10.1 FileTree

Shows project folders and files.

Responsibilities:

1. Load tree from backend.
2. Allow user to click a file.
3. Send selected file path to editor.

### 10.2 EditorPanel

Uses Monaco Editor.

Responsibilities:

1. Show file content.
2. Allow manual editing.
3. Save file manually.
4. Support syntax highlighting.

### 10.3 ChatPanel

Responsibilities:

1. Accept user prompt.
2. Send prompt to backend.
3. Show assistant responses.
4. Show tool activity logs in simple form.

Example UI:

```text
User:
Add a FastAPI login endpoint.

Agent:
I found user routes in app/api/users.py.
I will propose edits in:
- app/api/auth.py
- app/main.py
- requirements.txt
```

### 10.4 DiffViewer

Responsibilities:

1. Show file-level changes.
2. Show added and removed lines.
3. Provide Accept / Reject buttons.

### 10.5 TerminalPanel

Responsibilities:

1. Show command output.
2. Show errors.
3. Allow only pre-approved commands.

---

## 11. Agent Design

The agent is the core brain.

### 11.1 Agent Responsibilities

The coding agent should:

1. Understand user request.
2. Search codebase.
3. Read relevant files.
4. Decide whether changes are needed.
5. Propose edits.
6. Ask for approval before applying risky changes.
7. Run safe commands when needed.
8. Explain results in beginner-friendly language.

### 11.2 Agent System Instruction

Recommended first version instruction:

```text
You are a careful AI coding agent inside a user's project.

Your job:
- Understand the user's coding task.
- Inspect the project before changing anything.
- Use tools to read files and search the codebase.
- Propose edits as diffs.
- Never directly overwrite files unless the user approves.
- Never run unsafe terminal commands.
- Explain your steps simply.
- Prefer small, safe changes.
- If you are unsure, inspect more files before editing.

Rules:
- Do not delete files unless explicitly asked.
- Do not modify environment files containing secrets.
- Do not run commands like rm -rf, sudo, curl | bash, chmod 777, or package publish commands.
- Use project style and existing patterns.
```

---

## 12. Agent Tools

The agent should not directly access the file system. It should use tools.

### 12.1 list_files

Purpose:

```text
Inspect project structure.
```

Input:

```json
{
  "project_id": "abc123",
  "directory": "backend/app"
}
```

Output:

```json
{
  "files": [
    "main.py",
    "api/users.py",
    "models/user.py"
  ]
}
```

### 12.2 read_file

Purpose:

```text
Read a specific file.
```

Input:

```json
{
  "project_id": "abc123",
  "path": "backend/app/main.py"
}
```

Output:

```json
{
  "path": "backend/app/main.py",
  "content": "from fastapi import FastAPI..."
}
```

### 12.3 search_codebase

Purpose:

```text
Find relevant files/chunks using vector search.
```

Input:

```json
{
  "project_id": "abc123",
  "query": "login authentication JWT user model",
  "top_k": 5
}
```

Output:

```json
{
  "matches": [
    {
      "path": "backend/app/api/users.py",
      "score": 0.89,
      "content": "..."
    }
  ]
}
```

### 12.4 propose_edit

Purpose:

```text
Create a pending edit for user approval.
```

Input:

```json
{
  "project_id": "abc123",
  "path": "backend/app/api/auth.py",
  "old_content": "...",
  "new_content": "..."
}
```

Output:

```json
{
  "edit_id": "edit_001",
  "path": "backend/app/api/auth.py",
  "status": "pending",
  "diff": "--- old\n+++ new\n..."
}
```

### 12.5 apply_edit

This should usually be called by backend after user clicks **Accept**, not directly by the agent.

Input:

```json
{
  "edit_id": "edit_001"
}
```

Output:

```json
{
  "status": "applied"
}
```

### 12.6 run_terminal

Purpose:

```text
Run safe commands inside Docker.
```

Allowed example commands:

```text
pytest
python -m pytest
npm test
npm run build
npm run lint
python main.py
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Blocked commands:

```text
rm -rf
sudo
chmod 777
curl | bash
wget | sh
docker run
docker compose
npm publish
pip install from unknown URL
ssh
scp
```

---

## 13. Codebase Indexing Design

### 13.1 Why Indexing Is Needed

Without indexing, the agent may only see the opened file or small context. With indexing, it can search the whole project.

Example:

```text
User asks:
"Where is order payment validation happening?"

Index search can find:
- payment_service.py
- order_controller.py
- payment_model.py
- tests/test_payment.py
```

### 13.2 Indexing Steps

```text
Project files
   ↓
Filter ignored files
   ↓
Read text/code files
   ↓
Split into chunks
   ↓
Create embeddings
   ↓
Store vectors in Chroma
   ↓
Retrieve chunks when user asks questions
```

### 13.3 Files to Ignore

```text
node_modules/
.venv/
venv/
__pycache__/
.git/
dist/
build/
.next/
target/
*.png
*.jpg
*.jpeg
*.gif
*.mp4
*.zip
*.tar
*.lock
.env
```

### 13.4 Chunk Metadata

Each chunk should store:

```json
{
  "project_id": "abc123",
  "path": "backend/app/api/users.py",
  "language": "python",
  "start_line": 1,
  "end_line": 80,
  "chunk_type": "code"
}
```

---

## 14. Editing Design

### 14.1 Do Not Directly Overwrite Files

Bad design:

```text
Agent writes directly to file.
```

Better design:

```text
Agent proposes edit
       ↓
Backend stores pending edit
       ↓
Frontend shows diff
       ↓
User approves
       ↓
Backend writes file
```

### 14.2 Edit Object

```json
{
  "edit_id": "edit_001",
  "project_id": "abc123",
  "path": "backend/app/api/auth.py",
  "old_content_hash": "sha256...",
  "new_content": "...",
  "diff": "...",
  "status": "pending",
  "created_at": "2026-06-23T12:00:00"
}
```

### 14.3 Why Store old_content_hash?

Because the user may manually edit the file while the agent is preparing changes.

Before applying an edit:

```text
Check current file hash
       ↓
Compare with old_content_hash
       ↓
If same, apply
       ↓
If changed, ask user to refresh diff
```

---

## 15. Docker Sandbox Design

### 15.1 Why Docker Is Needed

The AI agent may run commands. Running commands directly on your host machine is risky.

Docker gives a controlled environment:

```text
User project mounted into container
       ↓
Command runs inside container
       ↓
Output captured
       ↓
Container is stopped/removed
```

### 15.2 Docker Runner Rules

For V1:

1. Run one command at a time.
2. Set timeout, example 30 seconds.
3. Restrict command list.
4. Mount project as read/write only if needed.
5. Do not mount host root.
6. Do not pass secret environment variables.
7. Limit CPU/memory if possible.
8. Capture stdout and stderr.

### 15.3 Example Command Request

```json
{
  "project_id": "abc123",
  "command": "pytest",
  "timeout_seconds": 30
}
```

### 15.4 Example Command Response

```json
{
  "status": "failed",
  "exit_code": 1,
  "stdout": "...",
  "stderr": "ModuleNotFoundError: No module named 'fastapi'"
}
```

---

## 16. API Documentation

### 16.1 Health Check

```http
GET /health
```

Response:

```json
{
  "status": "ok"
}
```

---

### 16.2 Create Project

```http
POST /projects
```

Request:

```json
{
  "name": "my-fastapi-app"
}
```

Response:

```json
{
  "project_id": "abc123",
  "name": "my-fastapi-app"
}
```

---

### 16.3 Get File Tree

```http
GET /projects/{project_id}/tree
```

Response:

```json
{
  "project_id": "abc123",
  "tree": [
    {
      "name": "backend",
      "type": "folder",
      "children": [
        {
          "name": "main.py",
          "type": "file",
          "path": "backend/main.py"
        }
      ]
    }
  ]
}
```

---

### 16.4 Read File

```http
GET /projects/{project_id}/files?path=backend/main.py
```

Response:

```json
{
  "path": "backend/main.py",
  "content": "from fastapi import FastAPI\n..."
}
```

---

### 16.5 Save File Manually

```http
PUT /projects/{project_id}/files
```

Request:

```json
{
  "path": "backend/main.py",
  "content": "from fastapi import FastAPI\n..."
}
```

Response:

```json
{
  "status": "saved"
}
```

---

### 16.6 Index Project

```http
POST /projects/{project_id}/index
```

Response:

```json
{
  "status": "indexed",
  "files_indexed": 42,
  "chunks_created": 180
}
```

---

### 16.7 Chat With Agent

```http
POST /projects/{project_id}/chat
```

Request:

```json
{
  "message": "Explain the authentication flow",
  "session_id": "session_001"
}
```

Response:

```json
{
  "message": "Authentication starts in api/auth.py...",
  "tool_calls": [
    {
      "tool": "search_codebase",
      "status": "success"
    },
    {
      "tool": "read_file",
      "status": "success"
    }
  ],
  "proposed_edits": []
}
```

---

### 16.8 Apply Proposed Edit

```http
POST /projects/{project_id}/edits/apply
```

Request:

```json
{
  "edit_id": "edit_001"
}
```

Response:

```json
{
  "status": "applied"
}
```

---

### 16.9 Run Terminal Command

```http
POST /projects/{project_id}/terminal/run
```

Request:

```json
{
  "command": "pytest"
}
```

Response:

```json
{
  "exit_code": 0,
  "stdout": "5 passed",
  "stderr": ""
}
```

---

## 17. Backend Implementation Roadmap

### Step 1: Create FastAPI project

Files:

```text
backend/app/main.py
backend/requirements.txt
```

Install:

```bash
pip install fastapi uvicorn python-dotenv
```

### Step 2: Add project storage

Create:

```text
backend/workspace/projects/
```

Each project:

```text
workspace/projects/{project_id}/
```

### Step 3: Add file APIs

Build:

```text
GET tree
GET file content
PUT save file
```

### Step 4: Add Monaco frontend

Build:

```text
React + Monaco Editor + FileTree
```

### Step 5: Add simple chat API

Before agent tools, return normal LLM response.

### Step 6: Add OpenAI Agents SDK

Create agent with tools:

```text
list_files
read_file
search_codebase
propose_edit
run_terminal
```

### Step 7: Add indexing with LlamaIndex + Chroma

Build index project endpoint.

### Step 8: Add diff approval

Agent creates pending edit.

Frontend shows diff.

User accepts.

Backend applies.

### Step 9: Add Docker sandbox

Run allowed commands only.

### Step 10: Add logging and safety checks

Store:

```text
messages
tool calls
edits
terminal commands
errors
```

---

## 18. Frontend Implementation Roadmap

### Step 1: Create React app

Recommended:

```bash
npm create vite@latest frontend -- --template react-ts
```

### Step 2: Install dependencies

```bash
npm install @monaco-editor/react axios
```

### Step 3: Build layout

```text
Left: file tree
Center: editor
Right: chat panel
Bottom: terminal output
```

### Step 4: Connect APIs

```text
GET file tree
GET file content
PUT save file
POST chat
POST index
POST apply edit
POST run command
```

### Step 5: Add DiffViewer

Use a diff package or custom line-by-line display.

---

## 19. Environment Variables

Create `.env.example`:

```env
OPENAI_API_KEY=your_openai_api_key
WORKSPACE_DIR=./workspace/projects
CHROMA_DIR=./chroma_db
SANDBOX_IMAGE=mini-agent-sandbox:latest
MAX_FILE_SIZE_KB=300
MAX_COMMAND_TIMEOUT_SECONDS=30
```

---

## 20. Security Checklist

### File Safety

- [ ] Block path traversal like `../../etc/passwd`.
- [ ] Restrict all file access to project folder.
- [ ] Ignore `.env`, private keys, credentials.
- [ ] Set max file size.
- [ ] Show diff before applying edit.
- [ ] Check file hash before applying edit.

### Command Safety

- [ ] Use Docker sandbox.
- [ ] Allowlist commands.
- [ ] Add timeout.
- [ ] Capture logs.
- [ ] Block network if not needed.
- [ ] Do not expose host Docker socket to container.
- [ ] Do not mount user home directory.
- [ ] Do not pass secrets to sandbox.

### Agent Safety

- [ ] Agent cannot directly call apply_edit.
- [ ] Agent cannot directly run arbitrary commands.
- [ ] Log all tool calls.
- [ ] Require approval for file writes.
- [ ] Require approval for dependency installation.

---

## 21. Agent Prompt Examples

### 21.1 Explain Project

```text
Read this codebase and explain the project in simple English.
Cover:
1. What the project does
2. Main pages/APIs
3. Main flow
4. Important files
5. How to run it
Do not edit files.
```

### 21.2 Debug Error

```text
I am getting this error:
[paste error]

Find the root cause by inspecting relevant files.
First explain the issue.
Then propose a minimal fix.
Do not apply changes until I approve.
```

### 21.3 Add Feature

```text
Add a login API using the existing user model.
Follow the current project structure.
Do not change database schema.
Propose edits first.
After I approve, run tests.
```

### 21.4 Generate Client Explanation

```text
Read this codebase and create a client-friendly explanation.
Do not include deep technical details.
Focus on business flow, features, and demo script.
Create CLIENT_DEMO_SCRIPT.md.
```

---

## 22. Minimum V1 Demo Scenario

For the first successful demo, use this flow:

```text
1. Open a small FastAPI or React project.
2. Click "Index Project".
3. Ask: "Explain this project."
4. Open one file in Monaco.
5. Ask: "Add a health check endpoint."
6. Agent proposes diff.
7. Accept diff.
8. Run command: pytest or uvicorn.
9. Show terminal output.
```

This proves that the app can:

```text
Read project
Understand code
Suggest edits
Apply approved changes
Run command safely
```

---

## 23. Data Models

### Project

```json
{
  "project_id": "abc123",
  "name": "demo-project",
  "path": "workspace/projects/abc123",
  "created_at": "2026-06-23T12:00:00"
}
```

### ChatMessage

```json
{
  "message_id": "msg_001",
  "session_id": "session_001",
  "role": "user",
  "content": "Explain this project",
  "created_at": "2026-06-23T12:00:00"
}
```

### ToolCall

```json
{
  "tool_call_id": "tool_001",
  "session_id": "session_001",
  "tool_name": "read_file",
  "input": {},
  "output_summary": "Read backend/app/main.py",
  "status": "success",
  "created_at": "2026-06-23T12:00:00"
}
```

### ProposedEdit

```json
{
  "edit_id": "edit_001",
  "project_id": "abc123",
  "path": "backend/app/main.py",
  "diff": "...",
  "status": "pending",
  "created_at": "2026-06-23T12:00:00"
}
```

---

## 24. Error Handling

### Common Errors

| Error | Reason | Solution |
|---|---|---|
| File not found | Wrong path | Refresh file tree |
| Index not found | Project not indexed | Click Index Project |
| Command blocked | Not in allowlist | Add safe command to allowlist |
| Edit conflict | File changed after diff | Regenerate diff |
| Docker timeout | Command took too long | Increase timeout or optimize command |
| Token limit | Too many files | Use search_codebase first |

---

## 25. Logging

Log these events:

```text
project_created
file_read
file_saved
project_indexed
chat_message_received
agent_tool_called
edit_proposed
edit_applied
terminal_command_started
terminal_command_finished
error
```

Example log:

```json
{
  "event": "agent_tool_called",
  "tool": "search_codebase",
  "project_id": "abc123",
  "query": "authentication flow",
  "timestamp": "2026-06-23T12:00:00"
}
```

---

## 26. Testing Plan

### Backend Tests

```text
test_project_create
test_file_tree
test_read_file
test_save_file
test_path_traversal_blocked
test_index_project
test_search_codebase
test_propose_edit
test_apply_edit
test_run_allowed_command
test_block_dangerous_command
```

### Frontend Tests

```text
File tree loads
File opens in editor
Chat message sends
Agent response displays
Diff viewer displays
Accept edit works
Terminal output displays
```

### Security Tests

```text
Try reading ../../etc/passwd
Try reading .env
Try running rm -rf
Try command timeout
Try huge file indexing
Try edit conflict
```

---

## 27. V1 Success Criteria

The first version is successful when:

1. User can open a project.
2. User can browse and edit files.
3. User can ask project questions.
4. Agent can use project search.
5. Agent can propose file edits.
6. User can review and apply edits.
7. Agent can run allowed commands in Docker.
8. Dangerous commands are blocked.
9. Project can be demonstrated end-to-end.

---

## 28. Future Version Ideas

### V2

```text
Git diff/checkpoints
Rollback changes
Project rules file
Streaming tool calls
Browser preview
Better dependency installation approval
Web search tool
```

### V3

```text
Multi-agent system
Architect agent
Debugger agent
Test writer agent
Documentation agent
Cloud workspace
Team collaboration
Plugin marketplace
```

---

## 29. References

- OpenAI Agents SDK: https://developers.openai.com/api/docs/guides/agents
- OpenAI Agents SDK Python docs: https://openai.github.io/openai-agents-python/agents/
- OpenAI Agents SDK tools: https://openai.github.io/openai-agents-python/tools/
- FastAPI docs: https://fastapi.tiangolo.com/
- FastAPI first steps and `/docs`: https://fastapi.tiangolo.com/tutorial/first-steps/
- Monaco Editor: https://microsoft.github.io/monaco-editor/
- Monaco React package: https://www.npmjs.com/package/@monaco-editor/react
- Chroma docs: https://docs.trychroma.com/docs/overview/getting-started
- Chroma Python client: https://docs.trychroma.com/reference/python/client
- LlamaIndex Chroma integration: https://developers.llamaindex.ai/python/framework/integrations/vector_stores/chroma_metadata_filter/
- Docker overview: https://docs.docker.com/get-started/docker-overview/
- Docker SDK for Python: https://docker-py.readthedocs.io/
