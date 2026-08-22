import { NavLink } from "react-router-dom";
import { Scale, MessageSquareText, FolderSearch, UploadCloud, Activity } from "lucide-react";
import clsx from "clsx";

const NAV_ITEMS = [
  { to: "/", label: "Ask", icon: MessageSquareText, end: true },
  { to: "/documents", label: "Document Search", icon: FolderSearch },
  { to: "/admin/ingestion", label: "Ingestion", icon: UploadCloud },
  { to: "/metrics", label: "Metrics", icon: Activity },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex bg-ink-950">
      <aside className="w-64 shrink-0 border-r border-ink-700 flex flex-col">
        <div className="px-5 py-6 border-b border-ink-700">
          <div className="flex items-center gap-2">
            <Scale className="w-6 h-6 text-accent-500" strokeWidth={1.75} />
            <span className="font-serif font-semibold text-lg text-parchment-50 leading-tight">
              Gov-Transparency
            </span>
          </div>
          <p className="mt-1 text-xs text-parchment-100/50 font-mono tracking-wide">
            JUDICIAL RECORDS INTELLIGENCE
          </p>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                clsx(
                  "flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors",
                  isActive
                    ? "bg-accent-500/15 text-accent-500"
                    : "text-parchment-100/70 hover:bg-ink-800 hover:text-parchment-50",
                )
              }
            >
              <Icon className="w-4 h-4" strokeWidth={1.75} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="px-5 py-4 border-t border-ink-700 text-xs text-parchment-100/40 leading-relaxed">
          Answers are grounded strictly in retrieved, publicly available
          federal court records. Not legal advice.
        </div>
      </aside>

      <main className="flex-1 min-w-0 flex flex-col">{children}</main>
    </div>
  );
}
