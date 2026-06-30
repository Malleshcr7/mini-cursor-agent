import React, { useState, useRef, useEffect } from "react";
import type { TerminalResult } from "../types";

interface TerminalPanelProps {
  onRunCommand: (command: string) => Promise<TerminalResult>;
}

interface CommandHistoryItem {
  command: string;
  output: string;
  isError: boolean;
}

export const TerminalPanel: React.FC<TerminalPanelProps> = ({
  onRunCommand,
}) => {
  const [input, setInput] = useState("");
  const [history, setHistory] = useState<CommandHistoryItem[]>([
    {
      command: "welcome",
      output: "Mini Cursor Sandboxed Terminal. Network disabled, 256MB RAM limit.\nAllowed commands: ls, cat, pytest, python, npm, npm run, build, etc.\n",
      isError: false,
    },
  ]);
  const [isRunning, setIsRunning] = useState(false);
  const outputRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (outputRef.current) {
      outputRef.current.scrollTop = outputRef.current.scrollHeight;
    }
  }, [history, isRunning]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const cmd = input.trim();
    if (!cmd || isRunning) return;

    setInput("");
    setIsRunning(true);
    setHistory((prev) => [...prev, { command: cmd, output: "Executing in container...", isError: false }]);

    try {
      const res = await onRunCommand(cmd);
      let outputText = "";
      let isErr = false;

      if (res.status === "success" || res.status === "failed") {
        outputText = res.stdout + (res.stderr ? `\nError:\n${res.stderr}` : "");
        isErr = res.exit_code !== 0 || !!res.stderr;
      } else {
        outputText = res.stderr || `Execution failed (status: ${res.status})`;
        isErr = true;
      }

      setHistory((prev) => {
        const next = [...prev];
        // update the last item
        next[next.length - 1] = {
          command: cmd,
          output: outputText || "(No output)\n",
          isError: isErr,
        };
        return next;
      });
    } catch (err: any) {
      setHistory((prev) => {
        const next = [...prev];
        next[next.length - 1] = {
          command: cmd,
          output: `Terminal Error: ${err.message || err}`,
          isError: true,
        };
        return next;
      });
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="terminal-panel">
      <div className="terminal-header">
        <span>💻 Sandboxed Sandbox Terminal</span>
        {isRunning && <span className="thinking-pulse">Running...</span>}
      </div>
      <div className="terminal-output" ref={outputRef}>
        {history.map((item, i) => (
          <div key={i} style={{ marginBottom: "8px" }}>
            {item.command !== "welcome" && (
              <div style={{ color: "#a855f7", fontWeight: "bold" }}>$ {item.command}</div>
            )}
            <div style={{ color: item.isError ? "#f87171" : "#38bdf8", whiteSpace: "pre-wrap" }}>
              {item.output}
            </div>
          </div>
        ))}
        {isRunning && <div style={{ color: "#6b7280" }}>$ {input}...</div>}
      </div>
      <form onSubmit={handleSubmit} className="terminal-input-wrapper">
        <span className="terminal-prompt">$</span>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Run commands (e.g., pytest, npm run dev)"
          className="terminal-input-box"
          disabled={isRunning}
        />
      </form>
    </div>
  );
};
