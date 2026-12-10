import { TestStatus } from "../lib/types";

const styles: Record<TestStatus, string> = {
  passed: "bg-good text-canvas",
  failed: "border border-bad text-bad",
  pending: "border border-muted text-muted",
};

const labels: Record<TestStatus, string> = {
  passed: "Passed",
  failed: "Failed",
  pending: "Pending",
};

export default function StatusBadge({
  status,
  large = false,
}: {
  status: TestStatus;
  large?: boolean;
}) {
  return (
    <span
      className={`inline-block shrink-0 rounded-full ${
        large ? "px-5 py-2 text-base" : "px-3 py-1 text-sm"
      } ${styles[status]}`}
    >
      {labels[status]}
    </span>
  );
}
