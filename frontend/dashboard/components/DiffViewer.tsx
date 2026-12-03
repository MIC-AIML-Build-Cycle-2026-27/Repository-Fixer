"use client";

import { DiffEditor, type BeforeMount } from "@monaco-editor/react";

type Props = {
  filename: string;
  original: string;
  patched: string;
};

// Picks syntax colouring from the file extension.
function languageFor(filename: string): string {
  const ext = filename.split(".").pop()?.toLowerCase();
  const map: Record<string, string> = {
    py: "python",
    ts: "typescript",
    tsx: "typescript",
    js: "javascript",
    jsx: "javascript",
    json: "json",
    java: "java",
    go: "go",
    rs: "rust",
    c: "c",
    cpp: "cpp",
  };
  return map[ext ?? ""] ?? "plaintext";
}

// Colours that match the dashboard (navy, lavender, rose).
const setupTheme: BeforeMount = (monaco) => {
  monaco.editor.defineTheme("repofixer", {
    base: "vs-dark",
    inherit: true,
    rules: [],
    colors: {
      "editor.background": "#0f2238",
      "editor.foreground": "#e8ecf2",
      "editorLineNumber.foreground": "#5d7391",
      "diffEditor.insertedTextBackground": "#7c6fb04d",
      "diffEditor.removedTextBackground": "#f0b8c84d",
      "diffEditor.insertedLineBackground": "#1c2b4a",
      "diffEditor.removedLineBackground": "#2b2438",
    },
  });
};

export default function DiffViewer({ filename, original, patched }: Props) {
  const lines = Math.max(original.split("\n").length, patched.split("\n").length);
  const height = Math.min(Math.max(lines * 22 + 30, 120), 420);

  return (
    <div className="mt-3 overflow-hidden rounded-[14px] border border-[#243a55]">
      <DiffEditor
        height={height}
        language={languageFor(filename)}
        original={original}
        modified={patched}
        theme="repofixer"
        beforeMount={setupTheme}
        loading={<p className="p-4 text-sm text-[#b0b7c0]">Loading diff...</p>}
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          automaticLayout: true,
          fontSize: 14,
        }}
      />
    </div>
  );
}
