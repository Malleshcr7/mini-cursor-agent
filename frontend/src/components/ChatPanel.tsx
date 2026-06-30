import React, { useState, useRef, useEffect } from "react";
import type { ChatMessage } from "../types";
import { Markdown } from "./Markdown";

interface ChatPanelProps {
  messages: ChatMessage[];
  onSendMessage: (message: string, autoAccept: boolean) => void;
  isThinking: boolean;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({
  messages,
  onSendMessage,
  isThinking,
}) => {
  const [autoAccept, setAutoAccept] = useState(false);
  const [input, setInput] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isThinking]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isThinking) return;
    onSendMessage(input.trim(), autoAccept);
    setInput("");
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="chat-panel">
      <div className="panel-header">
        <span>💬 Coding Agent</span>
        {isThinking && <span className="thinking-pulse">Thinking...</span>}
      </div>
      <div className="chat-messages">
        {messages.length === 0 && (
          <div style={{ textAlign: "center", color: "#6b7280", marginTop: "40px" }}>
            <span style={{ fontSize: "2rem", display: "block" }}>🤖</span>
            Ask the Agent to explore the codebase, edit files, or run tests.
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            {msg.reasoning && (
              <div className="message-reasoning">
                <details open>
                  <summary>💡 Thinking Process</summary>
                  <div className="reasoning-content">{msg.reasoning}</div>
                </details>
              </div>
            )}
            {msg.toolCalls && msg.toolCalls.length > 0 && (
              <div className="message-tools">
                {msg.toolCalls.map((tool, idx) => (
                  <div key={idx} className={`tool-call-status ${tool.status}`}>
                    {tool.status === "running" ? "⏳" : "✅"} <span>Running <strong>{tool.name}</strong>...</span>
                  </div>
                ))}
              </div>
            )}
            <div className="message-body">
              <Markdown content={msg.content} />
            </div>
          </div>
        ))}
        {isThinking && messages[messages.length - 1]?.role !== "assistant" && (
          <div className="chat-message assistant" style={{ fontStyle: "italic", color: "#9ca3af" }}>
            Agent is thinking or modifying files...
          </div>
        )}
        <div ref={endRef} />
      </div>
      <form onSubmit={handleSubmit} className="chat-input-wrapper">
        <div style={{ display: "flex", gap: "8px", width: "100%" }}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question or request a task..."
            className="chat-input"
            disabled={isThinking}
            style={{ flex: 1 }}
          />
          <button
            type="submit"
            className="btn btn-accent"
            disabled={isThinking || !input.trim()}
            style={{ height: "38px" }}
          >
            Send
          </button>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "6px", fontSize: "0.8rem", color: "#9ca3af", paddingLeft: "4px" }}>
          <input
            type="checkbox"
            id="auto-accept"
            checked={autoAccept}
            onChange={(e) => setAutoAccept(e.target.checked)}
            style={{ cursor: "pointer" }}
          />
          <label htmlFor="auto-accept" style={{ cursor: "pointer", userSelect: "none" }}>
            🛡️ Auto-apply proposed file changes
          </label>
        </div>
      </form>
    </div>
  );
};
