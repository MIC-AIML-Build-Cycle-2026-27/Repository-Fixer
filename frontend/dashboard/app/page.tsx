// Mock data. Later this will come from the pipeline team's API instead.
const data = {
  repo: "MIC-AIML-Build-Cycle-2026-27/Repository-Fixer",
  issue: {
    id: 12,
    title: "Login fails when email has uppercase letters",
    severity: "medium",
  },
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
  test_result: { status: "failed", tests_run: 14, tests_failed: 1 },
};

const card = "mb-4 rounded-[20px] border border-[#243a55] bg-[#0f2238] p-6";
const label = "mb-2 text-sm font-normal text-[#b0b7c0]";

export default function Home() {
  const t = data.test_result;
  const passed = t.status === "passed";

  return (
    <div className="min-h-screen bg-[#0a1a2f] font-light text-[#e8ecf2]">
      <main className="mx-auto max-w-3xl px-5 pb-16 pt-10">
        <h1 className="mb-1 text-4xl font-light tracking-tight">
          Repository Fixer
        </h1>
        <p className="mb-8 text-sm text-[#b0b7c0]">{data.repo}</p>

        <section className={card}>
          <h2 className={label}>Issue</h2>
          <p className="text-xl">{data.issue.title}</p>
          <p className="text-sm text-[#b0b7c0]">
            Issue #{data.issue.id}, severity: {data.issue.severity}
          </p>
        </section>

        <section className={card}>
          <h2 className={label}>Diagnosis</h2>
          <p className="text-xl">{data.triage.summary}</p>
          <p className="text-sm text-[#b0b7c0]">
            Checked by {data.triage.model},{" "}
            {data.triage.escalated
              ? "escalated for deeper review"
              : "not escalated"}
          </p>
        </section>

        <section className={card}>
          <h2 className={label}>Proposed fix</h2>
          <p className="font-mono text-sm text-[#b0b7c0]">
            {data.proposed_fix.file}
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <div className="overflow-x-auto rounded-[14px] bg-[#2b2438] p-4 text-[#f0b8c8]">
              <h3 className="mb-2 text-sm opacity-80">Before</h3>
              <code className="font-mono text-sm">
                - {data.proposed_fix.original}
              </code>
            </div>
            <div className="overflow-x-auto rounded-[14px] bg-[#1c2b4a] p-4 text-[#dcd0ff] shadow-[0_0_18px_rgba(220,208,255,0.12)]">
              <h3 className="mb-2 text-sm opacity-80">After</h3>
              <code className="font-mono text-sm">
                + {data.proposed_fix.patched}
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
                  : "inline-block rounded-full border border-[#f0b8c8] px-5 py-2 text-[#f0b8c8] shadow-[0_0_18px_rgba(240,184,200,0.25)]"
              }
            >
              {passed ? "Passed" : "Failed"}
            </span>
          </p>
          <p className="text-sm text-[#b0b7c0]">
            {t.tests_run - t.tests_failed} of {t.tests_run} tests passed
          </p>
        </section>
      </main>
    </div>
  );
}