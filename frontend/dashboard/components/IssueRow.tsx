import Link from "next/link";
import { Issue } from "../lib/types";
import StatusBadge from "./StatusBadge";

export default function IssueRow({ issue }: { issue: Issue }) {
  return (
    <li>
      <Link
        href={`/issues/${issue.id}`}
        className="flex items-center justify-between gap-4 rounded-2xl border border-line bg-surface p-5 transition hover:border-accent"
      >
        <div>
          <p className="text-lg">{issue.title}</p>
          <p className="text-sm text-muted">
            Issue #{issue.id}, severity: {issue.severity}
          </p>
        </div>
        <StatusBadge status={issue.test_result.status} />
      </Link>
    </li>
  );
}
