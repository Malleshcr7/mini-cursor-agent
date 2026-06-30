import React, { useState } from "react";
import type { FileTreeNode } from "../types";

interface FileTreeProps {
  nodes: FileTreeNode[];
  onFileSelect: (filePath: string) => void;
  selectedFilePath?: string;
}

export const FileTree: React.FC<FileTreeProps> = ({
  nodes,
  onFileSelect,
  selectedFilePath,
}) => {
  return (
    <div className="file-tree-container">
      {nodes.map((node) => (
        <FileTreeNodeComponent
          key={node.path}
          node={node}
          onFileSelect={onFileSelect}
          selectedFilePath={selectedFilePath}
          depth={0}
        />
      ))}
    </div>
  );
};

interface FileTreeNodeProps {
  node: FileTreeNode;
  onFileSelect: (filePath: string) => void;
  selectedFilePath?: string;
  depth: number;
}

const FileTreeNodeComponent: React.FC<FileTreeNodeProps> = ({
  node,
  onFileSelect,
  selectedFilePath,
  depth,
}) => {
  const [isOpen, setIsOpen] = useState(depth === 0);

  const isSelected = selectedFilePath === node.path;
  const isDir = node.type === "directory";

  const handleClick = () => {
    if (isDir) {
      setIsOpen(!isOpen);
    } else {
      onFileSelect(node.path);
    }
  };

  // Icon mapping
  const getIcon = () => {
    if (isDir) {
      return isOpen ? "📂" : "📁";
    }
    // File icon based on extension
    const ext = node.name.split(".").pop();
    switch (ext) {
      case "py":
        return "🐍";
      case "js":
      case "jsx":
        return "🟨";
      case "ts":
      case "tsx":
        return "🔷";
      case "css":
        return "🎨";
      case "html":
        return "🌐";
      case "json":
      case "md":
        return "📝";
      default:
        return "📄";
    }
  };

  return (
    <div className="tree-node">
      <div
        className={`node-row ${isSelected ? "selected" : ""}`}
        style={{ paddingLeft: `${depth * 12 + 6}px` }}
        onClick={handleClick}
      >
        <span className="node-icon">{getIcon()}</span>
        <span className="node-name">{node.name}</span>
      </div>
      {isDir && isOpen && node.children && (
        <div className="node-children">
          {node.children.map((child) => (
            <FileTreeNodeComponent
              key={child.path}
              node={child}
              onFileSelect={onFileSelect}
              selectedFilePath={selectedFilePath}
              depth={depth + 1}
            />
          ))}
        </div>
      )}
    </div>
  );
};
