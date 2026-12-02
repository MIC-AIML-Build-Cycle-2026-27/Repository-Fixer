// The shape of one issue's data. If the pipeline team's JSON differs, change it here.
export type Severity = "low" | "medium" | "high";
export type TestStatus = "passed" | "failed" | "pending";

export interface Issue {
  id: number;
  title: string;
  severity: Severity;
  repo: string;
  triage: {
    model: string;
    escalated: boolean;
    summary: string;
  };
  proposed_fix: {
    file: string;
    original: string;
    patched: string;
  };
  test_result: {
    status: TestStatus;
    tests_run: number;
    tests_failed: number;
  };
}