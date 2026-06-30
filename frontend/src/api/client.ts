/* ── API Client for Mini Cursor Agent Backend ── */

import axios from "axios";
import type {
  Project,
  FileTreeNode,
  FileContent,
  ChatResponse,
  IndexStats,
  EditProposal,
  TerminalResult,
} from "../types";

const API_BASE = "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 120_000, // 2 min for agent calls
  headers: { "Content-Type": "application/json" },
});

/* ── Projects ── */
export async function createProject(
  name: string,
  localPath: string
): Promise<Project> {
  const { data } = await api.post("/projects", {
    name,
    local_path: localPath,
  });
  return data;
}

export async function listProjects(): Promise<Project[]> {
  const { data } = await api.get("/projects");
  return data;
}

export async function getProject(projectId: string): Promise<Project> {
  const { data } = await api.get(`/projects/${projectId}`);
  return data;
}

/* ── File Tree ── */
export async function getFileTree(
  projectId: string
): Promise<FileTreeNode[]> {
  const { data } = await api.get(`/projects/${projectId}/tree`);
  return data;
}

/* ── Files ── */
export async function readFile(
  projectId: string,
  path: string
): Promise<FileContent> {
  const { data } = await api.get(`/projects/${projectId}/files`, {
    params: { path },
  });
  return data;
}

export async function writeFile(
  projectId: string,
  path: string,
  content: string
): Promise<void> {
  await api.put(`/projects/${projectId}/files`, { path, content });
}

/* ── Indexing ── */
export async function indexProject(projectId: string): Promise<IndexStats> {
  const { data } = await api.post(`/projects/${projectId}/index`);
  return data;
}

/* ── Chat ── */
export async function sendMessage(
  projectId: string,
  message: string,
  history?: Array<{ role: string; content: string }>
): Promise<ChatResponse> {
  const { data } = await api.post(`/projects/${projectId}/chat`, {
    message,
    conversation_history: history,
  });
  return data;
}

/* ── Edit Approval ── */
export async function getPendingEdits(
  projectId: string
): Promise<{ edits: EditProposal[] }> {
  const { data } = await api.get(`/projects/${projectId}/edits/pending`);
  return data;
}

export async function processEdit(
  projectId: string,
  editId: string,
  action: "approve" | "reject"
): Promise<{ edit_id: string; status: string; message: string }> {
  const { data } = await api.post(
    `/projects/${projectId}/edits/${editId}`,
    { action }
  );
  return data;
}

/* ── Terminal ── */
export async function runCommand(
  projectId: string,
  command: string,
  timeout = 30
): Promise<TerminalResult> {
  const { data } = await api.post(`/projects/${projectId}/terminal/run`, {
    command,
    timeout,
  });
  return data;
}

/* ── WebSocket ── */
export function createWebSocket(projectId: string): WebSocket {
  return new WebSocket(`ws://localhost:8000/projects/${projectId}/ws`);
}
