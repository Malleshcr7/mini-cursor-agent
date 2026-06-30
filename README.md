# Mini Cursor Agent

Mini Cursor Agent is a local web-based AI coding assistant. It indexes a project, lets you browse and read files, answers code questions, proposes edits for approval, and can run approved terminal commands in a Docker sandbox.

## Features

- FastAPI backend with project, file, indexing, chat, edit-approval, and terminal APIs
- React + Vite frontend with file tree, editor, chat, diff review, and terminal panels
- Chroma-backed code indexing for retrieval
- SQLite storage for projects and approvals
- Docker sandbox for safer command execution
- Configurable LLM and embedding providers through environment variables

## Tech Stack

- Backend: Python, FastAPI, Pydantic Settings, ChromaDB, aiosqlite
- Frontend: React, TypeScript, Vite, Monaco Editor, Axios
- Sandbox: Docker

## Project Structure

```text
.
|-- backend/                 # FastAPI API, agent, indexing, tools, storage
|-- docker/                  # Docker sandbox image definition
|-- frontend/                # React + Vite client
|-- docker-compose.yml       # Compose configuration
|-- start.sh                 # Local startup script for backend and frontend
`-- mini_cursor_agent_v1_documentation.md
```

## Prerequisites

- Python 3.12+
- Node.js 20+
- npm
- Docker, required for sandboxed terminal commands
- An OpenAI-compatible LLM endpoint, such as Ollama or OpenAI

## Setup

1. Clone the repository.

```bash
git clone <your-repo-url>
cd Own-SDK
```

2. Create the backend environment file.

```bash
cp backend/.env.example backend/.env
```

3. Edit `backend/.env` for your LLM and embedding provider.

The default example is configured for an Ollama-compatible endpoint. For OpenAI, set the provider, base URL, API key, and model values accordingly.

4. Build the sandbox image.

```bash
docker build -t mini-cursor-sandbox:latest -f docker/sandbox.Dockerfile docker
```

5. Start the app.

```bash
./start.sh
```

The script creates `backend/.venv`, installs Python dependencies, installs frontend dependencies, and starts both services.

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- Health check: `http://localhost:8000/health`

## Manual Development Commands

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

## Testing

Backend tests:

```bash
cd backend
source .venv/bin/activate
PYTHONPATH=. pytest
```

Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

## Configuration

Key backend environment variables are defined in `backend/.env.example`:

- `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `DEFAULT_MODEL`
- `EMBEDDING_PROVIDER`, `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY`, `EMBEDDING_MODEL`
- `WORKSPACE_DIR`, `CHROMA_DIR`, `DATABASE_URL`
- `SANDBOX_IMAGE`, `MAX_COMMAND_TIMEOUT_SECONDS`
- `MAX_FILE_SIZE_KB`, `MAX_INDEX_FILES`

Do not commit `backend/.env`, local databases, Chroma indexes, workspace files, virtual environments, or frontend build output.

## Public Repository Checklist

Before pushing to GitHub:

- Verify `backend/.env` does not get committed.
- Remove generated files such as `backend/data/`, `backend/chroma_db/`, `frontend/dist/`, caches, and logs.
- Keep `backend/.env.example` updated with safe placeholder values.
- Replace `<your-repo-url>` in this README after creating the GitHub repository.

## License

Add a license before publishing if you want others to use, modify, or distribute this project.
