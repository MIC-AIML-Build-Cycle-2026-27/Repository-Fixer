"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Dashboard" },
  { href: "/issues", label: "Issues" },
  { href: "/how-it-works", label: "How it works" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="border-b border-line md:min-h-screen md:w-56 md:shrink-0 md:border-b-0 md:border-r">
      <div className="px-5 py-5">
        <p className="font-serif text-xl">Repository Fixer</p>
        <p className="text-xs text-muted">AI agent dashboard</p>
      </div>
      <nav className="flex gap-1 px-3 pb-3 md:flex-col">
        {links.map((l) => {
          const active =
            l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
          return (
            <Link
              key={l.href}
              href={l.href}
              className={`rounded-lg px-3 py-2 text-sm transition ${
                active
                  ? "bg-surface text-accent"
                  : "text-muted hover:text-ink"
              }`}
            >
              {l.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
