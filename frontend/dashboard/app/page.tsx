import Link from "next/link";
import { getIssues } from "../lib/api";
import { TestStatus } from "../lib/types";

const badge: Record<TestStatus, string> = {
  passed:
    "bg-[#dcd0ff] text-[#0a1a2f] shadow-[0_0_14px_rgba(220,208,255,0.3)]",
  failed: "border border-[#f0b8c8] text-[#f0b8c8]",
  pending: "border border-[#b0b7c0] text-[#b0b7c0]",
};

const label: Record<TestStatus, string> = {
  passed: "Passed",
  failed: "Failed",
  pending: "Pending",
};

export default async function Home() {
  const issues = await getIssues();

  return (
    <div className="min-h-screen bg-[#0a1a2f] font-light text-[#e8ecf2]">
      <main className="mx-auto max-w-3xl px-5 pb-16 pt-10">
        <h1 className="mb-1 text-4xl font-light tracking-tight">
          Repository Fixer
        </h1>
        <p className="mb-8 text-sm text-[#b0b7c0]">
          {issues.length} issues analysed by the agent
        </p>

        <ul className="space-y-3">
          {issues.map((issue) => (
            <li key={issue.id}>
              <Link
                href={`/issues/${issue.id}`}
                className="flex items-center justify-between gap-4 rounded-[20px] border border-[#243a55] bg-[#0f2238] p-5 transition hover:border-[#dcd0ff]"
              >
                <div>
                  <p className="text-lg">{issue.title}</p>
                  <p className="text-sm text-[#b0b7c0]">
                    Issue #{issue.id}, severity: {issue.severity}
                  </p>
                </div>
                <span
                  className={`shrink-0 rounded-full px-4 py-1 text-sm font-normal ${badge[issue.test_result.status]}`}
                >
                  {label[issue.test_result.status]}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}