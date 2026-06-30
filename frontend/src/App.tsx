import { useState, useEffect, useRef } from "react";
import { FileTree } from "./components/FileTree";
import { EditorPanel } from "./components/EditorPanel";
import { ChatPanel } from "./components/ChatPanel";
import { TerminalPanel } from "./components/TerminalPanel";
import { DiffReview } from "./components/DiffReview";

import {
  listProjects,
  createProject,
  getProject,
  getFileTree,
  readFile,
  writeFile,
  indexProject,
  processEdit,
  runCommand,
  createWebSocket,
} from "./api/client";

import type {
  Project,
  FileTreeNode,
  FileContent,
  ChatMessage,
  EditProposal,
} from "./types";

function App() {
  /* ── Project State ── */
  const [projects, setProjects] = useState<Project[]>([]);
  const [currentProject, setCurrentProject] = useState<Project | null>(null);
  const [isCreatingProject, setIsCreatingProject] = useState(false);
  const [newProjName, setNewProjName] = useState("");
  const [newProjPath, setNewProjPath] = useState("");

  /* ── File System State ── */
  const [fileTree, setFileTree] = useState<FileTreeNode[]>([]);
  const [activeFile, setActiveFile] = useState<FileContent | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isIndexing, setIsIndexing] = useState(false);

  /* ── Chat State ── */
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isThinking, setIsThinking] = useState(false);
  const [pendingEdits, setPendingEdits] = useState<EditProposal[]>([]);

  /* ── WebSocket Connection ── */
  const wsRef = useRef<WebSocket | null>(null);
  const activeFilePathRef = useRef<string | null>(null);

  /* ── Layout Resizing & Collapse States ── */
  const [sidebarWidth, setSidebarWidth] = useState(260);
  const [chatWidth, setChatWidth] = useState(380);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isChatCollapsed, setIsChatCollapsed] = useState(false);

  const startResizeSidebar = (e: React.MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = sidebarWidth;

    const handleMouseMove = (moveEvent: MouseEvent) => {
      const newWidth = Math.max(150, Math.min(500, startWidth + (moveEvent.clientX - startX)));
      setSidebarWidth(newWidth);
    };

    const handleMouseUp = () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };

    document.addEventListener("mousemove", handleMouseMove);
    document.addEventListener("mouseup", handleMouseUp);
  };

  const startResizeChat = (e: React.MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = chatWidth;

    const handleMouseMove = (moveEvent: MouseEvent) => {
      const newWidth = Math.max(250, Math.min(600, startWidth - (moveEvent.clientX - startX)));
      setChatWidth(newWidth);
    };

    const handleMouseUp = () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };

    document.addEventListener("mousemove", handleMouseMove);
    document.addEventListener("mouseup", handleMouseUp);
  };

  const connectWS = (projectId: string) => {
    if (wsRef.current) {
      wsRef.current.close();
    }

    const ws = createWebSocket(projectId);

    ws.onopen = () => {
      console.log("WebSocket connected for project:", projectId);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "delta") {
          setMessages((prev) => {
            if (prev.length === 0) return prev;
            const copy = [...prev];
            const lastIndex = copy.length - 1;
            const last = copy[lastIndex];
            if (last && last.role === "assistant") {
              copy[lastIndex] = {
                ...last,
                content: (last.content || "") + data.content,
              };
            }
            return copy;
          });
        } else if (data.type === "reasoning_delta") {
          setMessages((prev) => {
            if (prev.length === 0) return prev;
            const copy = [...prev];
            const lastIndex = copy.length - 1;
            const last = copy[lastIndex];
            if (last && last.role === "assistant") {
              copy[lastIndex] = {
                ...last,
                reasoning: (last.reasoning || "") + data.content,
              };
            }
            return copy;
          });
        } else if (data.type === "tool_start") {
          setMessages((prev) => {
            if (prev.length === 0) return prev;
            const copy = [...prev];
            const lastIndex = copy.length - 1;
            const last = copy[lastIndex];
            if (last && last.role === "assistant") {
              const tools = last.toolCalls ? [...last.toolCalls] : [];
              tools.push({ name: data.name, args: data.arguments, status: "running" });
              copy[lastIndex] = {
                ...last,
                toolCalls: tools,
              };
            }
            return copy;
          });
        } else if (data.type === "tool_end") {
          setMessages((prev) => {
            if (prev.length === 0) return prev;
            const copy = [...prev];
            const lastIndex = copy.length - 1;
            const last = copy[lastIndex];
            if (last && last.role === "assistant" && last.toolCalls && last.toolCalls.length > 0) {
              const tools = [...last.toolCalls];
              tools[tools.length - 1] = { ...tools[tools.length - 1], status: "done" };
              copy[lastIndex] = {
                ...last,
                toolCalls: tools,
              };
            }
            return copy;
          });
        } else if (data.type === "completed") {
          setMessages((prev) => {
            if (prev.length === 0) return prev;
            const copy = [...prev];
            const lastIndex = copy.length - 1;
            const last = copy[lastIndex];
            if (last && last.role === "assistant") {
              copy[lastIndex] = {
                ...last,
                content: data.content,
              };
            }
            return copy;
          });
          setIsThinking(false);
          setPendingEdits(data.pending_edits || []);
          // Always refresh file tree and active file when execution completes
          getFileTree(projectId).then(setFileTree);
          if (activeFilePathRef.current) {
            handleFileSelect(activeFilePathRef.current);
          }
        } else if (data.type === "error") {
          setMessages((prev) => {
            if (prev.length === 0) return prev;
            const copy = [...prev];
            const lastIndex = copy.length - 1;
            const last = copy[lastIndex];
            if (last && last.role === "assistant") {
              copy[lastIndex] = {
                ...last,
                content: data.content,
              };
            }
            return copy;
          });
          setIsThinking(false);
        }
      } catch (err) {
        console.error("Error parsing WS message:", err);
      }
    };

    ws.onclose = () => {
      console.log("WebSocket closed");
    };

    wsRef.current = ws;
  };

  useEffect(() => {
    if (currentProject) {
      connectWS(currentProject.id);
    } else {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    }

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [currentProject?.id]);

  /* ── Startup: Load projects ── */
  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const list = await listProjects();
      setProjects(list);
      // Auto-select first project if available
      if (list.length > 0 && !currentProject) {
        handleSelectProject(list[0]);
      }
    } catch (err) {
      console.error("Failed to load projects", err);
    }
  };

  const handleSelectProject = async (proj: Project) => {
    setCurrentProject(proj);
    setActiveFile(null);
    setMessages([]);
    setPendingEdits([]);
    try {
      const tree = await getFileTree(proj.id);
      setFileTree(tree);
    } catch (err) {
      console.error("Failed to load file tree", err);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjName.trim() || !newProjPath.trim()) return;

    try {
      const newProj = await createProject(newProjName, newProjPath);
      setProjects((prev) => [...prev, newProj]);
      setCurrentProject(newProj);
      setIsCreatingProject(false);
      setNewProjName("");
      setNewProjPath("");
      handleSelectProject(newProj);
    } catch (err) {
      alert("Failed to create project. Please verify path exists on backend host.");
    }
  };

  const handleIndexProject = async () => {
    if (!currentProject || isIndexing) return;
    setIsIndexing(true);
    try {
      await indexProject(currentProject.id);
      // reload project details
      const details = await getProject(currentProject.id);
      setCurrentProject(details);
      // reload file tree
      const tree = await getFileTree(currentProject.id);
      setFileTree(tree);
      alert("Codebase indexed successfully!");
    } catch (err) {
      alert("Failed to index codebase.");
    } finally {
      setIsIndexing(false);
    }
  };

  /* ── File Selection & Save ── */
  const handleFileSelect = async (filePath: string) => {
    if (!currentProject) return;
    try {
      activeFilePathRef.current = filePath;
      const content = await readFile(currentProject.id, filePath);
      setActiveFile(content);
    } catch (err) {
      console.error("Failed to read file", err);
    }
  };

  const handleContentChange = (content: string) => {
    if (activeFile) {
      setActiveFile({ ...activeFile, content });
    }
  };

  const handleSaveFile = async () => {
    if (!currentProject || !activeFile || isSaving) return;
    setIsSaving(true);
    try {
      await writeFile(currentProject.id, activeFile.path, activeFile.content);
      // reload file info to update size etc
      await handleFileSelect(activeFile.path);
    } catch (err) {
      alert("Failed to save file.");
    } finally {
      setIsSaving(false);
    }
  };

  /* ── Chat Messages & Proposals ── */
  const handleSendMessage = async (content: string, autoAccept: boolean) => {
    if (!currentProject || isThinking) return;

    const userMsg: ChatMessage = { role: "user", content };
    const assistantMsg: ChatMessage = { role: "assistant", content: "", reasoning: "", toolCalls: [] };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setIsThinking(true);

    const history = messages.map((m) => ({ role: m.role, content: m.content }));

    const sendPayload = () => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ content, history, auto_accept: autoAccept }));
      } else {
        console.log("WebSocket not ready. Attempting to connect first...");
        connectWS(currentProject.id);
        const checkInterval = setInterval(() => {
          if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            clearInterval(checkInterval);
            wsRef.current.send(JSON.stringify({ content, history, auto_accept: autoAccept }));
          }
        }, 100);
        // Timeout after 5 seconds
        setTimeout(() => {
          clearInterval(checkInterval);
          if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
            setMessages((prev) => [
              ...prev,
              { role: "assistant", content: "Connection timed out. Please try sending again." }
            ]);
            setIsThinking(false);
          }
        }, 5000);
      }
    };

    sendPayload();
  };

  const handleEditAction = async (editId: string, action: "approve" | "reject") => {
    if (!currentProject) return;
    try {
      const res = await processEdit(currentProject.id, editId, action);
      alert(res.message);
      // Filter out completed proposal
      setPendingEdits((prev) => prev.filter((p) => p.id !== editId));
      // Refresh workspace elements
      const tree = await getFileTree(currentProject.id);
      setFileTree(tree);
      if (activeFile) {
        handleFileSelect(activeFile.path);
      }
    } catch (err: any) {
      alert(`Action failed: ${err.response?.data?.detail || err.message}`);
    }
  };

  /* ── Terminal Commands execution ── */
  const handleRunCommand = async (command: string) => {
    if (!currentProject) {
      throw new Error("No project selected.");
    }
    return await runCommand(currentProject.id, command);
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="logo">
          🛸 Mini Cursor V1 <span>SANDBOXED</span>
        </div>

        <div className="project-selector">
          {currentProject ? (
            <>
              <select
                className="select-input"
                value={currentProject.id}
                onChange={(e) => {
                  const selected = projects.find((p) => p.id === e.target.value);
                  if (selected) handleSelectProject(selected);
                }}
              >
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.local_path})
                  </option>
                ))}
              </select>
              <button
                className="btn btn-secondary btn-accent"
                onClick={handleIndexProject}
                disabled={isIndexing}
              >
                {isIndexing ? "Indexing..." : "Index Codebase"}
              </button>
            </>
          ) : (
            <span style={{ color: "#6b7280" }}>No project loaded</span>
          )}
          <button className="btn" onClick={() => setIsCreatingProject(true)}>
            + New Project
          </button>
        </div>
      </header>

      {/* Main Workspace Layout */}
      {currentProject ? (
        <div className="workspace-grid">
          {/* File Tree Panel */}
          {isSidebarCollapsed ? (
            <div 
              className="sidebar-collapsed-bar" 
              onClick={() => setIsSidebarCollapsed(false)}
              style={{
                width: "48px",
                borderRight: "1px solid var(--border-muted)",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                paddingTop: "16px",
                cursor: "pointer",
                background: "rgba(255, 255, 255, 0.02)",
                transition: "background 0.2s",
              }}
              title="Expand Files Panel"
            >
              <span style={{ fontSize: "1.2rem", marginBottom: "16px" }}>📁</span>
              <span style={{ writingMode: "vertical-rl", textTransform: "uppercase", fontSize: "0.75rem", letterSpacing: "1px", color: "var(--text-secondary)" }}>
                Files
              </span>
            </div>
          ) : (
            <div className="sidebar-panel" style={{ width: `${sidebarWidth}px`, flexShrink: 0 }}>
              <div className="panel-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span>Files</span>
                <button
                  onClick={() => setIsSidebarCollapsed(true)}
                  style={{
                    background: "none",
                    border: "none",
                    color: "var(--text-secondary)",
                    cursor: "pointer",
                    padding: "2px 6px",
                    fontSize: "0.9rem",
                    transition: "color 0.2s"
                  }}
                  title="Collapse Files"
                >
                  ◀
                </button>
              </div>
              <div className="panel-body">
                <FileTree
                  nodes={fileTree}
                  onFileSelect={handleFileSelect}
                  selectedFilePath={activeFile?.path}
                />
              </div>
            </div>
          )}

          {/* Left Resizer Bar */}
          {!isSidebarCollapsed && (
            <div className="resizer-bar" onMouseDown={startResizeSidebar} />
          )}

          {/* Editor & Terminal Panel */}
          <div className="center-panel" style={{ flex: 1, minWidth: 0 }}>
            <EditorPanel
              activeFile={activeFile}
              onContentChange={handleContentChange}
              onSave={handleSaveFile}
            />
            <TerminalPanel onRunCommand={handleRunCommand} />
          </div>

          {/* Right Resizer Bar */}
          {!isChatCollapsed && (
            <div className="resizer-bar" onMouseDown={startResizeChat} />
          )}

          {/* Chat & Propose-Edit Panel */}
          {isChatCollapsed ? (
            <div 
              className="chat-collapsed-bar" 
              onClick={() => setIsChatCollapsed(false)}
              style={{
                width: "48px",
                borderLeft: "1px solid var(--border-muted)",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                paddingTop: "16px",
                cursor: "pointer",
                background: "rgba(255, 255, 255, 0.02)",
                transition: "background 0.2s",
              }}
              title="Expand Chat Panel"
            >
              <span style={{ fontSize: "1.2rem", marginBottom: "16px" }}>💬</span>
              <span style={{ writingMode: "vertical-rl", textTransform: "uppercase", fontSize: "0.75rem", letterSpacing: "1px", color: "var(--text-secondary)" }}>
                Chat & Edits
              </span>
            </div>
          ) : (
            <div className="right-panel" style={{ width: `${chatWidth}px`, flexShrink: 0 }}>
              <div className="panel-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span>Chat & Proposals</span>
                <button
                  onClick={() => setIsChatCollapsed(true)}
                  style={{
                    background: "none",
                    border: "none",
                    color: "var(--text-secondary)",
                    cursor: "pointer",
                    padding: "2px 6px",
                    fontSize: "0.9rem",
                    transition: "color 0.2s"
                  }}
                  title="Collapse Chat"
                >
                  ▶
                </button>
              </div>
              <ChatPanel
                messages={messages}
                onSendMessage={handleSendMessage}
                isThinking={isThinking}
              />
              <DiffReview proposals={pendingEdits} onAction={handleEditAction} />
            </div>
          )}
        </div>
      ) : (
        <div style={{ display: "flex", flex: 1, alignItems: "center", justifyContent: "center", flexDirection: "column", gap: "16px" }}>
          <h2>Welcome to Mini Cursor Agent</h2>
          <p style={{ color: "#9ca3af" }}>Create a project to start exploring and editing code safely.</p>
          <button className="btn btn-accent" onClick={() => setIsCreatingProject(true)}>
            + Create / Register Project
          </button>
        </div>
      )}

      {/* Create Project Modal Overlay */}
      {isCreatingProject && (
        <div className="modal-overlay">
          <div className="modal-content glass-panel">
            <h3 style={{ margin: 0, borderBottom: "1px solid rgba(255,255,255,0.1)", paddingBottom: "12px" }}>
              Register Local Project
            </h3>
            <form onSubmit={handleCreateProject} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
              <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                <label style={{ fontSize: "0.85rem", color: "#9ca3af" }}>Project Name</label>
                <input
                  type="text"
                  placeholder="e.g. My SDK"
                  value={newProjName}
                  onChange={(e) => setNewProjName(e.target.value)}
                  className="text-input"
                  required
                />
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                <label style={{ fontSize: "0.85rem", color: "#9ca3af" }}>Local Absolute Path</label>
                <input
                  type="text"
                  placeholder="e.g. /home/user/my-sdk"
                  value={newProjPath}
                  onChange={(e) => setNewProjPath(e.target.value)}
                  className="text-input"
                  required
                />
              </div>
              <div className="modal-actions">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setIsCreatingProject(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-accent">
                  Create Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
