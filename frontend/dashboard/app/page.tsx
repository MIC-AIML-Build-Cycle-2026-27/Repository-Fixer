import Link from "next/link";
import { getIssues } from "../lib/api";
import IssueRow from "../components/IssueRow";

export default async function Dashboard() {
  const issues = await getIssues();
  const count = (s: string) =>
    issues.filter((i) => i.test_result.status === s).length;
  const attention = issues.filter(
    (i) => i.test_result.status === "failed" || i.severity === "high",
  );

  const stats = [
    { label: "Issues analysed", value: issues.length },
    { label: "Fixes passed", value: count("passed") },
    { label: "Fixes failed", value: count("failed") },
    { label: "Awaiting tests", value: count("pending") },
  ];

  return (
    <main className="mx-auto max-w-4xl px-6 pb-16 pt-10">
      <h1 className="text-4xl">Dashboard</h1>
      <p className="mb-8 text-muted">
        What the agent has found and fixed in your repository.
      </p>

      <section className="mb-10 grid grid-cols-2 gap-3 md:grid-cols-4">
        {stats.map((s) => (
          <div
            key={s.label}
            className="rounded-2xl border border-line bg-surface p-5"
          >
            <p className="text-4xl text-accent">{s.value}</p>
            <p className="text-sm text-muted">{s.label}</p>
          </div>
        ))}
      </section>

      <section className="mb-10">
        <h2 className="mb-3 text-2xl">Needs attention</h2>
        {attention.length === 0 ? (
          <p className="text-muted">Nothing needs attention right now.</p>
        ) : (
          <ul className="space-y-3">
            {attention.map((issue) => (
              <IssueRow key={issue.id} issue={issue} />
            ))}
          </ul>
        )}
      </section>

      <section>
        <div className="mb-3 flex items-baseline justify-between">
          <h2 className="text-2xl">Latest issues</h2>
          <Link href="/issues" className="text-sm text-accent hover:underline">
            View all
          </Link>
        </div>
        <ul className="space-y-3">
          {issues.slice(0, 3).map((issue) => (
            <IssueRow key={issue.id} issue={issue} />
          ))}
        </ul>
      </section>
    </main>
  );
}
