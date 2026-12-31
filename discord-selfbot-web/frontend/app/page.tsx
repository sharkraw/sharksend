"use client";
import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import TokenCard from "@/components/TokenCard";
import { api } from "@/lib/api";
import { Plus, Apple, Flame, ScrollText, Activity, Users, Send, Hash, RefreshCw } from "lucide-react";

export default function Page() {
  const [tab, setTab] = useState("dashboard");
  const [clients, setClients] = useState<any[]>([]);
  const [manualValues, setManualValues] = useState<Record<string, any>>({});
  const [autoValues, setAutoValues] = useState<Record<string, any>>({});
  const [demands, setDemands] = useState<Record<string, string>>({});
  const [valuesTab, setValuesTab] = useState<"manual" | "auto">("manual");
  const [token, setToken] = useState("");
  const [fFruit, setFFruit] = useState("");
  const [fValue, setFValue] = useState("");
  const [fEmoji, setFEmoji] = useState("");
  const [fDemand, setFDemand] = useState("");
  const [dFruit, setDFruit] = useState("");
  const [dText, setDText] = useState("");
  const [logs, setLogs] = useState<Record<string, string[]>>({});
  const [syncStatus, setSyncStatus] = useState<any>({});

  const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const refresh = async () => {
    try {
      setClients(await api.listClients());
      const vals = await api.getValues();
      setManualValues(vals.manual || {});
      setAutoValues(vals.auto || {});
      setDemands(await api.getDemands());
      const st = await fetch(`${BASE}/api/sync/status`).then(r => r.json()).catch(() => ({}));
      setSyncStatus(st);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    const wsUrl = BASE.replace(/^http/, "ws") + "/ws/logs";
    const ws = new WebSocket(wsUrl);
    ws.onmessage = (e) => {
      try { setLogs(JSON.parse(e.data)); } catch {}
    };
    return () => ws.close();
  }, []);

  const addToken = async () => {
    if (!token.trim()) return;
    await api.addClient(token.trim());
    setToken("");
    refresh();
  };

  const addManualValue = async () => {
    if (!fFruit || !fValue) return;
    await fetch(`${BASE}/api/values/manual`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        fruit: fFruit.toLowerCase(),
        value: parseFloat(fValue),
        icon: fEmoji || "",
        demand: fDemand || "",
      }),
    });
    setFFruit(""); setFValue(""); setFEmoji(""); setFDemand("");
    refresh();
  };

  const delManualValue = async (fruit: string) => {
    await fetch(`${BASE}/api/values/manual/${encodeURIComponent(fruit)}`, { method: "DELETE" });
    refresh();
  };

  const triggerSync = async () => {
    await fetch(`${BASE}/api/sync`, { method: "POST" });
    refresh();
  };

  const addDemand = async () => {
    if (!dFruit || !dText) return;
    await fetch(`${BASE}/api/demands`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ fruit: dFruit.toLowerCase(), text: dText }),
    });
    setDFruit(""); setDText("");
    refresh();
  };

  const totalActiveSenders = clients.reduce((sum, c) => sum + (c.senders_active || 0), 0);
  const readyClients = clients.filter((c) => c.ready).length;
  const manualCount = Object.keys(manualValues).length;
  const autoCount = Object.keys(autoValues).length;

  return (
    <div className="flex min-h-screen bg-bg">
      <Sidebar tab={tab} setTab={setTab} />
      <main className="flex-1 p-8 max-w-6xl">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold capitalize">SharkSend {tab}</h1>
            <p className="text-sm text-gray-400">Manage accounts, senders, values & logs</p>
          </div>
          <div className="flex items-center gap-2 text-xs px-3 py-1.5 rounded-full bg-panel border border-border">
            <span className={`w-2 h-2 rounded-full ${readyClients > 0 ? "bg-ok" : "bg-danger"}`} />
            {readyClients > 0 ? "Backend Online" : "No Clients Ready"}
          </div>
        </div>

        {tab === "dashboard" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="card">
                <div className="flex items-center gap-2 text-gray-400 text-sm"><Users size={15} /> Clients</div>
                <div className="text-3xl font-bold mt-2">{clients.length}</div>
              </div>
              <div className="card">
                <div className="flex items-center gap-2 text-gray-400 text-sm"><Send size={15} /> Active Senders</div>
                <div className="text-3xl font-bold mt-2 text-ok">{totalActiveSenders}</div>
              </div>
              <div className="card">
                <div className="flex items-center gap-2 text-gray-400 text-sm"><Apple size={15} /> Manual Values</div>
                <div className="text-3xl font-bold mt-2">{manualCount}</div>
              </div>
              <div className="card">
                <div className="flex items-center gap-2 text-gray-400 text-sm"><Flame size={15} /> Auto Values</div>
                <div className="text-3xl font-bold mt-2">{autoCount}</div>
              </div>
            </div>

            <div className="card">
              <div className="text-sm font-semibold text-gray-300 mb-3">Quick Actions</div>
              <div className="flex flex-wrap gap-3">
                <button onClick={() => setTab("tokens")} className="btn btn-primary flex items-center gap-2"><Plus size={15} /> Add Token</button>
                <button onClick={() => setTab("values")} className="btn btn-ghost flex items-center gap-2"><Apple size={15} /> Fruit Values</button>
                <button onClick={() => setTab("demands")} className="btn btn-ghost flex items-center gap-2"><Flame size={15} /> Demands</button>
                <button onClick={() => setTab("logs")} className="btn btn-ghost flex items-center gap-2"><ScrollText size={15} /> Live Logs</button>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center gap-2 text-sm font-semibold text-gray-300 mb-3"><Activity size={15} /> Connected Clients & Active Senders</div>
              {clients.length === 0 ? (
                <div className="text-sm text-gray-400">No clients connected yet.</div>
              ) : (
                <div className="space-y-4">
                  {clients.map((c) => (
                    <div key={c.index} className="bg-panel2 border border-border rounded-lg p-4">
                      <div className="flex items-center justify-between mb-3">
                        <div>
                          <div className="font-semibold">{c.username}</div>
                          <div className="text-xs text-gray-400">#{c.index} · {c.ready ? "Ready" : "Connecting..."} · {c.active ? "Active" : "Off"} · {c.lang?.toUpperCase()} · `{c.prefix}`</div>
                        </div>
                        <div className="text-right text-xs text-gray-400">
                          <div className="text-ok">{c.senders_active || 0} active</div>
                          <div>{c.senders_paused || 0} paused</div>
                        </div>
                      </div>
                      {c.senders && c.senders.length > 0 ? (
                        <div className="space-y-2 mt-3 pt-3 border-t border-border/60">
                          {c.senders.map((s: any, i: number) => (
                            <div key={s.channel_id} className="flex items-start justify-between gap-3 bg-black/30 rounded-lg px-3 py-2 text-xs">
                              <div className="flex items-start gap-2 min-w-0">
                                <span className="mt-0.5 text-gray-400">#{i + 1}</span>
                                <div className="min-w-0">
                                  <div className="flex items-center gap-1.5 font-medium text-gray-200 truncate">
                                    <Hash size={12} className="text-accent shrink-0" />
                                    <span className="truncate">{s.channel_name}</span>
                                    {s.guild_name && <span className="text-gray-500 truncate">· {s.guild_name}</span>}
                                  </div>
                                  <div className="text-gray-400 truncate mt-0.5">↳ {s.text || "(no text)"}</div>
                                </div>
                              </div>
                              <div className="flex items-center gap-2 shrink-0">
                                <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${s.state === "active" ? "bg-ok/20 text-ok" : "bg-yellow-500/20 text-yellow-400"}`}>
                                  {s.state === "active" ? "▶ ACTIVE" : "⏸ PAUSED"}
                                </span>
                                <span className="text-gray-300 font-mono">{s.delay}s</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-xs text-gray-500 mt-2">No active senders.</div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "tokens" && (
          <div className="space-y-4">
            <div className="card flex gap-2">
              <input className="input" placeholder="Discord token..." value={token} onChange={(e) => setToken(e.target.value)} />
              <button className="btn btn-primary" onClick={addToken}>Add</button>
            </div>
            <div className="space-y-3">
              {clients.map((c) => (
                <TokenCard key={c.index} c={c} onDelete={async () => { await api.removeClient(c.index); refresh(); }} />
              ))}
            </div>
          </div>
        )}

        {tab === "values" && (
          <div className="space-y-4">
            <div className="card flex items-center justify-between">
              <div className="flex items-center gap-3 text-sm">
                <button onClick={triggerSync} className="btn btn-primary flex items-center gap-2">
                  <RefreshCw size={14} /> Sync Auto Values Now
                </button>
                <span className="text-gray-400 text-xs">
                  {syncStatus.time ? `Last sync: ${new Date(syncStatus.time * 1000).toLocaleTimeString()} (${syncStatus.count} fruits)` : "Never synced"}
                </span>
              </div>
              <div className="text-xs text-gray-400">Auto every 15 min</div>
            </div>

            <div className="flex gap-2">
              <button
                onClick={() => setValuesTab("manual")}
                className={`px-4 py-2 rounded-lg text-sm font-medium border ${
                  valuesTab === "manual"
                    ? "bg-accent/20 text-accent border-accent"
                    : "bg-panel border-border text-gray-400 hover:text-gray-200"
                }`}
              >
                📌 Manual Values ({manualCount})
              </button>
              <button
                onClick={() => setValuesTab("auto")}
                className={`px-4 py-2 rounded-lg text-sm font-medium border ${
                  valuesTab === "auto"
                    ? "bg-accent/20 text-accent border-accent"
                    : "bg-panel border-border text-gray-400 hover:text-gray-200"
                }`}
              >
                ⚡ Automatic Values ({autoCount})
              </button>
            </div>

            {valuesTab === "manual" && (
              <div className="space-y-4">
                <div className="card flex flex-wrap gap-2">
                  <input className="input max-w-[100px]" placeholder="Icon" value={fEmoji} onChange={(e) => setFEmoji(e.target.value)} />
                  <input className="input" placeholder="fruit" value={fFruit} onChange={(e) => setFFruit(e.target.value)} />
                  <input className="input" placeholder="value" value={fValue} onChange={(e) => setFValue(e.target.value)} />
                  <input className="input" placeholder="demand" value={fDemand} onChange={(e) => setFDemand(e.target.value)} />
                  <button className="btn btn-primary" onClick={addManualValue}>+ Add Manual</button>
                </div>
                <div className="card">
                  <table className="w-full text-sm">
                    <thead className="text-gray-400 text-left">
                      <tr><th>Icon</th><th>Fruit</th><th>Value</th><th>Demand</th><th /></tr>
                    </thead>
                    <tbody>
                      {Object.entries(manualValues).map(([f, info]: any) => (
                        <tr key={f} className="border-t border-border">
                          <td className="py-2 text-lg">{info.icon || "—"}</td>
                          <td className="capitalize">{f}</td>
                          <td>{Number(info.value).toLocaleString()}</td>
                          <td className="text-gray-400">{info.demand || "—"}</td>
                          <td className="text-right">
                            <button className="btn btn-ghost" onClick={() => delManualValue(f)}>Remove</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {valuesTab === "auto" && (
              <div className="card">
                <table className="w-full text-sm">
                  <thead className="text-gray-400 text-left">
                    <tr><th>Icon</th><th>Fruit</th><th>Value</th><th>Trend</th><th>Demand</th><th>Updated</th></tr>
                  </thead>
                  <tbody>
                    {Object.entries(autoValues).map(([f, info]: any) => (
                      <tr key={f} className="border-t border-border">
                        <td className="py-2 text-lg">{info.icon || "—"}</td>
                        <td className="capitalize">{f}</td>
                        <td>{Number(info.value).toLocaleString()}</td>
                        <td>
                          {info.trend > 0 ? <span className="text-ok">▲ +{info.trend.toLocaleString()}</span>
                           : info.trend < 0 ? <span className="text-danger">▼ {info.trend.toLocaleString()}</span>
                           : <span className="text-gray-500">—</span>}
                        </td>
                        <td className="text-gray-400">{info.demand || "—"}</td>
                        <td className="text-gray-500 text-xs">{info.updated ? new Date(info.updated * 1000).toLocaleTimeString() : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {tab === "demands" && (
          <div className="space-y-4">
            <div className="card flex gap-2">
              <input className="input" placeholder="fruit" value={dFruit} onChange={(e) => setDFruit(e.target.value)} />
              <input className="input" placeholder="demand text" value={dText} onChange={(e) => setDText(e.target.value)} />
              <button className="btn btn-primary" onClick={addDemand}>Set</button>
            </div>
            <div className="card">
              {Object.entries(demands).map(([f, d]) => (
                <div key={f} className="flex justify-between items-center border-b border-border py-2">
                  <div><span className="capitalize font-medium">{f}</span> — <span className="text-gray-400">{d}</span></div>
                  <button className="btn btn-ghost" onClick={async () => { await api.delDemand(f); refresh(); }}>Remove</button>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "logs" && (
          <div className="space-y-4">
            {Object.entries(logs).map(([idx, lines]) => (
              <div key={idx} className="card">
                <div className="text-sm text-gray-400 mb-2">Client #{idx}</div>
                <pre className="bg-black/40 rounded p-3 text-xs overflow-auto max-h-64">
                  {lines.join("\n") || "No logs yet."}
                </pre>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
