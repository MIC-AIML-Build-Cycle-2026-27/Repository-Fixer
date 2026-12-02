import { Issue } from "./types";

const repo = "MIC-AIML-Build-Cycle-2026-27/Repository-Fixer";

// Fake data until the pipeline API is ready.
export const mockIssues: Issue[] = [
  {
    id: 12,
    title: "Login fails when email has uppercase letters",
    severity: "medium",
    repo,
    triage: {
      model: "groq-first-pass",
      escalated: false,
      summary: "Email comparison is case-sensitive in auth.py",
    },
    proposed_fix: {
      file: "auth.py",
      original: "if user.email == email:",
      patched: "if user.email.lower() == email.lower():",
    },
    test_result: { status: "passed", tests_run: 14, tests_failed: 0 },
  },
  {
    id: 15,
    title: "Crash when uploading an empty file",
    severity: "high",
    repo,
    triage: {
      model: "gpt-5.6-sol",
      escalated: true,
      summary: "Upload handler reads the first byte without checking size",
    },
    proposed_fix: {
      file: "upload.py",
      original: "first = data[0]",
      patched: "first = data[0] if data else None",
    },
    test_result: { status: "failed", tests_run: 20, tests_failed: 2 },
  },
  {
    id: 17,
    title: "Typo in the password reset email subject",
    severity: "low",
    repo,
    triage: {
      model: "groq-first-pass",
      escalated: false,
      summary: "Subject line says 'Pasword' instead of 'Password'",
    },
    proposed_fix: {
      file: "emails.py",
      original: 'subject = "Pasword reset"',
      patched: 'subject = "Password reset"',
    },
    test_result: { status: "pending", tests_run: 0, tests_failed: 0 },
  },
  {
    id: 21,
    title: "Pagination returns duplicate items on page 2",
    severity: "medium",
    repo,
    triage: {
      model: "groq-first-pass",
      escalated: false,
      summary: "Offset is calculated from page number without subtracting 1",
    },
    proposed_fix: {
      file: "pagination.py",
      original: "offset = page * size",
      patched: "offset = (page - 1) * size",
    },
    test_result: { status: "passed", tests_run: 9, tests_failed: 0 },
  },
];