import React from "react";
import type { EditProposal } from "../types";

interface DiffReviewProps {
  proposals: EditProposal[];
  onAction: (editId: string, action: "approve" | "reject") => void;
}

export const DiffReview: React.FC<DiffReviewProps> = ({
  proposals,
  onAction,
}) => {
  if (proposals.length === 0) return null;

  // Simple unified diff rendering helper
  const renderDiff = (oldContent: string, newContent: string) => {
    const oldLines = oldContent.split("\n");
    const newLines = newContent.split("\n");
    
    // Very simple line-by-line render for V1 (longer files will be summarized)
    return (
      <>
        {oldLines.slice(0, 10).map((l, i) => (
          <div key={`del-${i}`} className="diff-line-del">- {l}</div>
        ))}
        {oldLines.length > 10 && <div style={{ color: "#6b7280" }}>... {oldLines.length - 10} more lines ...</div>}
        {newLines.slice(0, 10).map((l, i) => (
          <div key={`add-${i}`} className="diff-line-add">+ {l}</div>
        ))}
        {newLines.length > 10 && <div style={{ color: "#6b7280" }}>... {newLines.length - 10} more lines ...</div>}
      </>
    );
  };

  return (
    <div className="diff-review-container">
      <div className="diff-header">
        <h4 style={{ margin: 0, color: "#f59e0b" }}>⚠️ Pending Code Proposals ({proposals.length})</h4>
      </div>
      {proposals.map((prop) => (
        <div key={prop.id} className="diff-card">
          <div className="diff-card-header">
            <strong>{prop.file_path}</strong>
            <span style={{ fontSize: "0.75rem", background: "rgba(245, 158, 11, 0.1)", color: "#f59e0b", padding: "2px 6px", borderRadius: "4px" }}>
              {prop.is_new_file ? "New File" : "Modification"}
            </span>
          </div>
          <div style={{ padding: "8px 12px", fontSize: "0.85rem", color: "#d1d5db" }}>
            <strong>Reason:</strong> {prop.explanation}
          </div>
          <div className="diff-card-body">
            {renderDiff(prop.old_content, prop.new_content)}
          </div>
          <div className="diff-actions">
            <button
              onClick={() => onAction(prop.id, "reject")}
              className="btn btn-secondary btn-danger"
              style={{ padding: "4px 10px", fontSize: "0.8rem" }}
            >
              Reject
            </button>
            <button
              onClick={() => onAction(prop.id, "approve")}
              className="btn btn-success"
              style={{ padding: "4px 10px", fontSize: "0.8rem" }}
            >
              Approve & Apply
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};
