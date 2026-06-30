import React from "react";

interface MarkdownProps {
  content: string;
}

export const Markdown: React.FC<MarkdownProps> = ({ content }) => {
  if (!content) return null;

  // Split by line
  const lines = content.split("\n");
  const renderedElements: React.ReactNode[] = [];
  
  let inCodeBlock = false;
  let codeBlockLanguage = "";
  let codeBlockLines: string[] = [];

  const renderInline = (text: string): React.ReactNode[] => {
    const parts: React.ReactNode[] = [];
    let lastIndex = 0;
    
    // Regex matches inline code `code` or bold **text** or *italic*
    const regex = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;
    let match;
    let idx = 0;

    while ((match = regex.exec(text)) !== null) {
      const matchText = match[0];
      const matchStart = match.index;

      // Text before match
      if (matchStart > lastIndex) {
        parts.push(<span key={`text-${idx}`}>{text.substring(lastIndex, matchStart)}</span>);
        idx++;
      }

      if (matchText.startsWith("`") && matchText.endsWith("`")) {
        parts.push(
          <code
            key={`inline-code-${idx}`}
            style={{
              background: "rgba(255, 255, 255, 0.08)",
              padding: "2px 5px",
              borderRadius: "4px",
              fontFamily: "monospace",
              fontSize: "0.85em",
              color: "#00f2fe",
              border: "1px solid rgba(255, 255, 255, 0.05)",
            }}
          >
            {matchText.slice(1, -1)}
          </code>
        );
      } else if (matchText.startsWith("**") && matchText.endsWith("**")) {
        parts.push(<strong key={`bold-${idx}`}>{matchText.slice(2, -2)}</strong>);
      } else if (matchText.startsWith("*") && matchText.endsWith("*")) {
        parts.push(<em key={`italic-${idx}`}>{matchText.slice(1, -1)}</em>);
      }
      idx++;
      lastIndex = regex.lastIndex;
    }

    if (lastIndex < text.length) {
      parts.push(<span key={`text-end-${idx}`}>{text.substring(lastIndex)}</span>);
    }

    return parts.length > 0 ? parts : [text];
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // Code block check
    if (line.trim().startsWith("```")) {
      if (inCodeBlock) {
        // Close code block
        const lang = codeBlockLanguage;
        const codeText = codeBlockLines.join("\n");
        renderedElements.push(
          <div
            key={`code-block-wrapper-${i}`}
            className="markdown-code-block"
            style={{
              background: "#111827",
              borderRadius: "8px",
              border: "1px solid rgba(255, 255, 255, 0.08)",
              overflow: "hidden",
              margin: "12px 0",
            }}
          >
            {lang && (
              <div
                style={{
                  background: "#1f2937",
                  padding: "4px 12px",
                  fontSize: "0.75rem",
                  color: "#9ca3af",
                  borderBottom: "1px solid rgba(255, 255, 255, 0.05)",
                  fontFamily: "monospace",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <span>{lang}</span>
                <span
                  style={{ cursor: "pointer", userSelect: "none" }}
                  onClick={() => navigator.clipboard.writeText(codeText)}
                  title="Copy code"
                >
                  📋 Copy
                </span>
              </div>
            )}
            <pre
              style={{
                margin: 0,
                padding: "12px",
                overflowX: "auto",
                fontFamily: "monospace",
                fontSize: "0.85rem",
                color: "#e5e7eb",
                lineHeight: "1.4",
              }}
            >
              <code>{codeText}</code>
            </pre>
          </div>
        );
        codeBlockLines = [];
        inCodeBlock = false;
      } else {
        inCodeBlock = true;
        codeBlockLanguage = line.trim().slice(3).trim();
      }
      continue;
    }

    if (inCodeBlock) {
      codeBlockLines.push(line);
      continue;
    }

    // Headers
    if (line.startsWith("# ")) {
      renderedElements.push(
        <h1 key={`h1-${i}`} style={{ fontSize: "1.3rem", fontWeight: "700", margin: "14px 0 6px 0", color: "#ffffff" }}>
          {renderInline(line.substring(2))}
        </h1>
      );
    } else if (line.startsWith("## ")) {
      renderedElements.push(
        <h2 key={`h2-${i}`} style={{ fontSize: "1.15rem", fontWeight: "600", margin: "12px 0 6px 0", color: "#f3f4f6" }}>
          {renderInline(line.substring(3))}
        </h2>
      );
    } else if (line.startsWith("### ")) {
      renderedElements.push(
        <h3 key={`h3-${i}`} style={{ fontSize: "1.05rem", fontWeight: "600", margin: "10px 0 4px 0", color: "#e5e7eb" }}>
          {renderInline(line.substring(4))}
        </h3>
      );
    }
    // Lists
    else if (line.trim().startsWith("- ") || line.trim().startsWith("* ")) {
      const cleanLine = line.trim().substring(2);
      renderedElements.push(
        <ul key={`ul-${i}`} style={{ listStyleType: "disc", paddingLeft: "18px", margin: "3px 0" }}>
          <li style={{ color: "#d1d5db" }}>{renderInline(cleanLine)}</li>
        </ul>
      );
    }
    // Number lists
    else if (/^\d+\.\s/.test(line.trim())) {
      const match = line.trim().match(/^(\d+)\.\s(.*)/);
      if (match) {
        renderedElements.push(
          <ol key={`ol-${i}`} style={{ listStyleType: "decimal", paddingLeft: "18px", margin: "3px 0" }}>
            <li style={{ color: "#d1d5db" }}>{renderInline(match[2])}</li>
          </ol>
        );
      }
    }
    // Empty lines
    else if (line.trim() === "") {
      renderedElements.push(<div key={`br-${i}`} style={{ height: "6px" }} />);
    }
    // Blockquote
    else if (line.startsWith("> ")) {
      renderedElements.push(
        <blockquote
          key={`quote-${i}`}
          style={{
            borderLeft: "3px solid #00f2fe",
            paddingLeft: "10px",
            color: "#9ca3af",
            margin: "8px 0",
            fontStyle: "italic",
          }}
        >
          {renderInline(line.substring(2))}
        </blockquote>
      );
    }
    // Normal paragraph
    else {
      renderedElements.push(
        <p key={`p-${i}`} style={{ margin: "4px 0", lineHeight: "1.5", color: "#d1d5db" }}>
          {renderInline(line)}
        </p>
      );
    }
  }

  return <div className="markdown-container">{renderedElements}</div>;
};
