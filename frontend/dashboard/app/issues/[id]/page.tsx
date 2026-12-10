import Link from "next/link";
import { notFound } from "next/navigation";
import { getIssue, getIssues } from "../../../lib/api";
import DiffViewer from "../../../components/DiffViewer";
import StatusBadge from "../../../components/StatusBadge";

const card = "mb-4 rounded-2xl border border-line bg-surface p-6";
const label = "mb-2 text-sm text-muted";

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

  return (
    <main className="mx-auto max-w-4xl px-6 pb-16 pt-10">
      <Link href="/issues" className="text-sm text-muted hover:text-accent">
        &larr; All issues
      </Link>
      <h1 className="mb-1 mt-4 text-4xl">Issue #{issue.id}</h1>
      <p className="mb-8 text-sm text-muted">{issue.repo}</p>

      <section className={card}>
        <h2 className={label}>Issue</h2>
        <p className="text-xl">{issue.title}</p>
        <p className="text-sm text-muted">Severity: {issue.severity}</p>
      </section>

      <section className={card}>
        <h2 className={label}>Diagnosis</h2>
        <p className="text-xl">{issue.triage.summary}</p>
        <p className="text-sm text-muted">
          Checked by {issue.triage.model},{" "}
          {issue.triage.escalated
            ? "escalated for deeper review"
            : "not escalated"}
        </p>
      </section>

      <section className={card}>
        <h2 className={label}>Proposed fix</h2>
        <p className="font-mono text-sm text-muted">{issue.proposed_fix.file}</p>
        <DiffViewer
          filename={issue.proposed_fix.file}
          original={issue.proposed_fix.original}
          patched={issue.proposed_fix.patched}
        />
      </section>

      <section className={card}>
        <h2 className={label}>Test result</h2>
        <p className="mb-2">
          <StatusBadge status={t.status} large />
        </p>
        <p className="text-sm text-muted">
          {t.status === "pending"
            ? "Tests have not run yet"
            : `${t.tests_run - t.tests_failed} of ${t.tests_run} tests passed`}
        </p>
      </section>
    </main>
  );
}
