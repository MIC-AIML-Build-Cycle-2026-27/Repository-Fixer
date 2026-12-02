import { Issue } from "./types";
import { mockIssues } from "./mock";

// The only place the app gets data from.
// When the pipeline API is ready, replace the bodies with fetch() calls,
// for example: const res = await fetch(`${API_URL}/issues`); return res.json();

export async function getIssues(): Promise<Issue[]> {
  return mockIssues;
}

export async function getIssue(id: number): Promise<Issue | undefined> {
  return mockIssues.find((issue) => issue.id === id);
}