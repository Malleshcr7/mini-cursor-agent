import React from "react";
import Editor from "@monaco-editor/react";
import type { FileContent } from "../types";

interface EditorPanelProps {
  activeFile: FileContent | null;
  onContentChange?: (content: string) => void;
  onSave?: () => void;
}

export const EditorPanel: React.FC<EditorPanelProps> = ({
  activeFile,
  onContentChange,
  onSave,
}) => {
  if (!activeFile) {
    return (
      <div className="editor-wrapper" style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "100%", background: "#1e1e1e", color: "#6b7280" }}>
        <div style={{ textAlign: "center" }}>
          <span style={{ fontSize: "3rem", display: "block", marginBottom: "1rem" }}>📭</span>
          No file open. Select a file from the tree to edit.
        </div>
      </div>
    );
  }

  // Map backend file language to Monaco editor support
  const getMonacoLanguage = (lang: string | null) => {
    if (!lang) return "plaintext";
    const mapped = lang.toLowerCase();
    if (mapped === "python") return "python";
    if (mapped === "typescript") return "typescript";
    if (mapped === "javascript") return "javascript";
    if (mapped === "css") return "css";
    if (mapped === "html") return "html";
    if (mapped === "json") return "json";
    if (mapped === "markdown") return "markdown";
    return "plaintext";
  };

  const handleEditorChange = (value: string | undefined) => {
    if (onContentChange && value !== undefined) {
      onContentChange(value);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    // Save on Ctrl + S / Cmd + S
    if ((e.ctrlKey || e.metaKey) && e.key === "s") {
      e.preventDefault();
      if (onSave) {
        onSave();
      }
    }
  };

  return (
    <div className="editor-wrapper" onKeyDown={handleKeyDown}>
      <div className="editor-header">
        <div className="editor-tabs">
          <div className="tab active">
            <span>📄</span> {activeFile.path.split("/").pop()}
          </div>
        </div>
        <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
          <span style={{ fontSize: "0.8rem", color: "#9ca3af" }}>
            {(activeFile.size_bytes / 1024).toFixed(2)} KB
          </span>
          <button className="btn btn-secondary" style={{ padding: "4px 10px", fontSize: "0.8rem" }} onClick={onSave}>
            Save (Ctrl+S)
          </button>
        </div>
      </div>
      <div className="monaco-editor-container">
        <Editor
          height="100%"
          language={getMonacoLanguage(activeFile.language)}
          theme="vs-dark"
          value={activeFile.content}
          onChange={handleEditorChange}
          options={{
            fontSize: 14,
            minimap: { enabled: true },
            lineNumbers: "on",
            scrollbar: {
              vertical: "visible",
              horizontal: "visible",
            },
            automaticLayout: true,
          }}
        />
      </div>
    </div>
  );
};
