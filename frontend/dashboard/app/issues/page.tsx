import { getIssues } from "../../lib/api";
import IssueRow from "../../components/IssueRow";

export default async function IssuesPage() {
  const issues = await getIssues();

  return (
    <main className="mx-auto max-w-4xl px-6 pb-16 pt-10">
      <h1 className="text-4xl">Issues</h1>
      <p className="mb-8 text-muted">
        {issues.length} issues analysed by the agent. Open one to see the
        proposed fix.
      </p>
      <ul className="space-y-3">
        {issues.map((issue) => (
          <IssueRow key={issue.id} issue={issue} />
        ))}
      </ul>
    </main>
  );
}
