"use client";

import { DiffEditor, type BeforeMount } from "@monaco-editor/react";

type Props = { filename: string; original: string; patched: string };

// Picks syntax colouring from the file extension.
function languageFor(filename: string): string {
  const ext = filename.split(".").pop()?.toLowerCase();
  const map: Record<string, string> = {
    py: "python", ts: "typescript", tsx: "typescript", js: "javascript",
    jsx: "javascript", json: "json", java: "java", go: "go", rs: "rust",
    c: "c", cpp: "cpp",
  };
  return map[ext ?? ""] ?? "plaintext";
}

// Editor colours that match the dashboard palette.
const setupTheme: BeforeMount = (monaco) => {
  monaco.editor.defineTheme("repofixer", {
    base: "vs-dark",
    inherit: true,
    rules: [
      { token: "keyword", foreground: "e6a84a" },
      { token: "number", foreground: "f0c98a" },
      { token: "string", foreground: "a3d6ab" },
      { token: "comment", foreground: "6b8577", fontStyle: "italic" },
      { token: "identifier", foreground: "f2ede1" },
      { token: "delimiter", foreground: "a9b5a8" },
      { token: "type", foreground: "f0c98a" },
    ],
    colors: {
      "editor.background": "#1e3028",
      "editor.foreground": "#f2ede1",
      "editorLineNumber.foreground": "#6b8577",
      "editorGutter.background": "#1e3028",
      "diffEditor.insertedLineBackground": "#a3d6ab2e",
      "diffEditor.removedLineBackground": "#f0a48c2e",
      "diffEditor.insertedTextBackground": "#a3d6ab5c",
      "diffEditor.removedTextBackground": "#f0a48c5c",
      "diffEditorGutter.insertedLineBackground": "#a3d6ab40",
      "diffEditorGutter.removedLineBackground": "#f0a48c40",
      "diffEditor.diagonalFill": "#31493e",
    },
  });
};

export default function DiffViewer({ filename, original, patched }: Props) {
  const lines = Math.max(original.split("\n").length, patched.split("\n").length);
  const height = Math.min(Math.max(lines * 22 + 30, 120), 420);

  return (
    <div className="mt-3 overflow-hidden rounded-xl border border-line">
      <DiffEditor
        height={height}
        language={languageFor(filename)}
        original={original}
        modified={patched}
        theme="repofixer"
        beforeMount={setupTheme}
        loading={<p className="p-4 text-sm text-muted">Loading diff...</p>}
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          automaticLayout: true,
          fontSize: 14,
          renderOverviewRuler: false,
          bracketPairColorization: { enabled: false },
          padding: { top: 10, bottom: 10 },
        }}
      />
    </div>
  );
}