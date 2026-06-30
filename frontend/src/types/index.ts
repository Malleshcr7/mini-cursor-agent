/* ── Type definitions for Mini Cursor Agent V1 ── */

export interface Project {
  id: string;
  name: string;
  local_path: string;
  status: string;
  indexed_at: string | null;
  created_at: string;
  updated_at: string;
  file_count: number;
  chunk_count: number;
}

export interface FileTreeNode {
  name: string;
  path: string;
  type: "file" | "directory";
  language: string | null;
  children: FileTreeNode[] | null;
}

export interface FileContent {
  path: string;
  content: string;
  language: string;
  size_bytes: number;
  encoding: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  reasoning?: string;
  toolCalls?: Array<{ name: string; args: string; status: "running" | "done" }>;
  timestamp?: string;
}

export interface EditProposal {
  id: string;
  file_path: string;
  old_content: string;
  new_content: string;
  explanation: string;
  status: string;
  is_new_file: boolean;
}

export interface ChatResponse {
  response: string;
  pending_edits: EditProposal[];
  status: string;
}

export interface IndexStats {
  project_id: string;
  files_scanned: number;
  files_indexed: number;
  chunks_created: number;
  errors: Array<{ path: string; error: string }>;
}

export interface TerminalResult {
  command: string;
  status: string;
  exit_code: number;
  stdout: string;
  stderr: string;
}
