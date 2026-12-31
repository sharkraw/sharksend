"use client";
import { House, Key, Apple, Flame, ScrollText } from "lucide-react";
const items = [
  { key: "dashboard", label: "Dashboard", icon: House },
  { key: "tokens", label: "Tokens", icon: Key },
  { key: "values", label: "Fruit Values", icon: Apple },
  { key: "demands", label: "Demands", icon: Flame },
  { key: "logs", label: "Logs", icon: ScrollText },
];

export default function Sidebar({ tab, setTab }: { tab: string; setTab: (t: string) => void }) {
  return (
    <aside className="w-60 bg-panel border-r border-border min-h-screen p-4">
      <div className="text-xl font-bold mb-8">
        <span className="text-accent">Shark</span>Send
      </div>
      <nav className="space-y-1">
        {items.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm ${
              tab === key ? "bg-accent/20 text-accent" : "text-gray-400 hover:bg-panel2"
            }`}
          >
            <Icon size={16} />
            {label}
          </button>
        ))}
      </nav>
    </aside>
  );
}
