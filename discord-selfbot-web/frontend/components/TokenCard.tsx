"use client";
import { Trash2, User } from "lucide-react";

export default function TokenCard({ c, onDelete }: { c: any; onDelete: () => void }) {
  return (
    <div className="card flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-full bg-accent/30 flex items-center justify-center">
          <User size={18} />
        </div>
        <div>
          <div className="font-semibold">{c.username}</div>
          <div className="text-xs text-gray-400">
            #{c.index} · {c.ready ? "Ready" : "Connecting..."} · uptime {c.uptime}s
          </div>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-xs px-2 py-1 rounded bg-panel2 border border-border">
          {c.lang.toUpperCase()}
        </span>
        <span className={`text-xs px-2 py-1 rounded ${c.active ? "bg-ok/20 text-ok" : "bg-danger/20 text-danger"}`}>
          {c.active ? "Active" : "Off"}
        </span>
        <button onClick={onDelete} className="btn btn-ghost">
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
}
