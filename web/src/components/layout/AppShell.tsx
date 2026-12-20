import type { ReactNode } from "react";

interface AppShellProps {
  children: ReactNode;
}

const navigation = [
  { label: "Dashboard", icon: "¦" },
  { label: "Documents", icon: "?" },
  { label: "Support Tickets", icon: "?" },
  { label: "AI Assistant", icon: "?" },
];

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen bg-surface">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-slate-200 bg-white md:block">
        <div className="border-b border-slate-200 px-6 py-5">
          <h1 className="text-xl font-bold text-atlas-700">Atlas Copilot</h1>
          <p className="mt-1 text-xs text-text-secondary">
            Knowledge workspace
          </p>
        </div>

        <nav className="space-y-1 p-4" aria-label="Main navigation">
          {navigation.map((item, index) => (
            <a
              key={item.label}
              href="#"
              aria-current={index === 0 ? "page" : undefined}
              className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium ${
                index === 0
                  ? "bg-atlas-50 text-atlas-700"
                  : "text-slate-600 hover:bg-slate-50"
              }`}
            >
              <span aria-hidden="true">{item.icon}</span>
              {item.label}
            </a>
          ))}
        </nav>
      </aside>

      <div className="md:pl-64">
        <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-6">
          <p className="font-semibold text-text-primary">Workspace</p>
          <span className="text-sm text-text-secondary">Atlas Admin</span>
        </header>

        <main className="p-6">{children}</main>
      </div>
    </div>
  );
}
