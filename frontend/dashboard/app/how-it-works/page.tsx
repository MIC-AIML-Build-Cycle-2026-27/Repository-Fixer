const steps = [
  {
    title: "1. An issue arrives",
    text: "A new issue or pull request appears on GitHub. A webhook tells the pipeline about it straight away.",
  },
  {
    title: "2. The code is scanned",
    text: "Fixed rules (Semgrep) and a code parser (Tree-sitter) find suspicious lines and collect the surrounding code.",
  },
  {
    title: "3. The AI takes a look",
    text: "A fast model gives each file a first look. Risky or unclear files are passed to a stronger model for a deeper review.",
  },
  {
    title: "4. A fix is proposed",
    text: "The agent writes a targeted change and checks it against the project's tests in an isolated environment.",
  },
  {
    title: "5. You review the result",
    text: "This dashboard shows the diagnosis, the before and after code, and whether the tests passed.",
  },
];

export default function HowItWorks() {
  return (
    <main className="mx-auto max-w-4xl px-6 pb-16 pt-10">
      <h1 className="text-4xl">How it works</h1>
      <p className="mb-8 max-w-2xl text-muted">
        Repository Fixer is an AI agent that reads a repository issue, proposes
        a fix, and tests it before anything is suggested to a human.
      </p>
      <ol className="space-y-3">
        {steps.map((s) => (
          <li
            key={s.title}
            className="rounded-2xl border border-line bg-surface p-5"
          >
            <h2 className="mb-1 text-xl text-accent">{s.title}</h2>
            <p className="text-muted">{s.text}</p>
          </li>
        ))}
      </ol>
    </main>
  );
}
