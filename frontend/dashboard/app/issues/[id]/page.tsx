import Link from "next/link";
import { notFound } from "next/navigation";
import { getIssue, getIssues } from "../../../lib/api";

const card = "mb-4 rounded-[20px] border border-[#243a55] bg-[#0f2238] p-6";
const label = "mb-2 text-sm font-normal text-[#b0b7c0]";

// Tells Next.js which issue pages exist.
export async function generateStaticParams() {
  const issues = await getIssues();
  return issues.map((issue) => ({ id: String(issue.id) }));
}

export default async function IssuePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const issue = await getIssue(Number(id));
  if (!issue) notFound();

  const t = issue.test_result;
  const passed = t.status === "passed";
  const pending = t.status === "pending";

  return (
    <div className="min-h-screen bg-[#0a1a2f] font-light text-[#e8ecf2]">
      <main className="mx-auto max-w-3xl px-5 pb-16 pt-10">
        <Link href="/" className="text-sm text-[#b0b7c0] hover:text-[#dcd0ff]">
          &larr; All issues
        </Link>
        <h1 className="mb-1 mt-4 text-4xl font-light tracking-tight">
          Issue #{issue.id}
        </h1>
        <p className="mb-8 text-sm text-[#b0b7c0]">{issue.repo}</p>

        <section className={card}>
          <h2 className={label}>Issue</h2>
          <p className="text-xl">{issue.title}</p>
          <p className="text-sm text-[#b0b7c0]">Severity: {issue.severity}</p>
        </section>

        <section className={card}>
          <h2 className={label}>Diagnosis</h2>
          <p className="text-xl">{issue.triage.summary}</p>
          <p className="text-sm text-[#b0b7c0]">
            Checked by {issue.triage.model},{" "}
            {issue.triage.escalated
              ? "escalated for deeper review"
              : "not escalated"}
          </p>
        </section>

        <section className={card}>
          <h2 className={label}>Proposed fix</h2>
          <p className="font-mono text-sm text-[#b0b7c0]">
            {issue.proposed_fix.file}
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <div className="overflow-x-auto rounded-[14px] bg-[#2b2438] p-4 text-[#f0b8c8]">
              <h3 className="mb-2 text-sm opacity-80">Before</h3>
              <code className="font-mono text-sm">
                - {issue.proposed_fix.original}
              </code>
            </div>
            <div className="overflow-x-auto rounded-[14px] bg-[#1c2b4a] p-4 text-[#dcd0ff] shadow-[0_0_18px_rgba(220,208,255,0.12)]">
              <h3 className="mb-2 text-sm opacity-80">After</h3>
              <code className="font-mono text-sm">
                + {issue.proposed_fix.patched}
              </code>
            </div>
          </div>
        </section>

        <section className={card}>
          <h2 className={label}>Test result</h2>
          <p className="mb-2">
            <span
              className={
                passed
                  ? "inline-block rounded-full bg-[#dcd0ff] px-5 py-2 text-[#0a1a2f] shadow-[0_0_22px_rgba(220,208,255,0.35)]"
                  : pending
                    ? "inline-block rounded-full border border-[#b0b7c0] px-5 py-2 text-[#b0b7c0]"
                    : "inline-block rounded-full border border-[#f0b8c8] px-5 py-2 text-[#f0b8c8] shadow-[0_0_18px_rgba(240,184,200,0.25)]"
              }
            >
              {passed ? "Passed" : pending ? "Pending" : "Failed"}
            </span>
          </p>
          <p className="text-sm text-[#b0b7c0]">
            {pending
              ? "Tests have not run yet"
              : `${t.tests_run - t.tests_failed} of ${t.tests_run} tests passed`}
          </p>
        </section>
      </main>
    </div>
  );
}
