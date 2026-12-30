"use client";
import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import TokenCard from "@/components/TokenCard";
import { api } from "@/lib/api";

export default function Page() {
  const [tab, setTab] = useState("dashboard");
  const [clients, setClients] = useState<any[]>([]);
  const [values, setValues] = useState<Record<string, number>>({});
  const [demands, setDemands] = useState<Record<string, string>>({});
  const [token, setToken] = useState("");
  const [fFruit, setFFruit] = useState("");
  const [fValue, setFValue] = useState("");
  const [fEmoji, setFEmoji] = useState("");
  const [logs, setLogs] = useState<Record<string, string[]>>({});

  const refresh = async () => {
    try {
      setClients(await api.listClients());
      setValues(await api.getValues());
      setDemands(await api.getDemands());
    } catch (e) { console.error(e); }
  };

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    const wsUrl = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000")
      .replace(/^http/, "ws") + "/ws/logs";
    const ws = new WebSocket(wsUrl);
    ws.onmessage = (e) => { try { setLogs(JSON.parse(e.data)); } catch {} };
    return () => ws.close();
  }, []);

  const addToken = async () => {
    if (!token.trim()) return;
    await api.addClient(token.trim());
    setToken(""); refresh();
  };

  const addValue = async () => {
    if (!fFruit || !fValue) return;
    await api.setValue(fFruit.toLowerCase(), parseFloat(fValue), fEmoji || undefined);
    setFFruit(""); setFValue(""); setFEmoji(""); refresh();
  };

  return (
    <div className="flex">
      <Sidebar tab={tab} setTab={setTab} />
      <main className="flex-1 p-8 max-w-5xl">
        <h1 className="text-2xl font-bold mb-6 capitalize">{tab}</h1>

        {tab === "dashboard" && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="card"><div className="text-gray-400 text-sm">Clients</div>
              <div className="text-3xl font-bold">{clients.length}</div></div>
            <div className="card"><div className="text-gray-400 text-sm">Values</div>
              <div className="text-3xl font-bold">{Object.keys(values).length}</div></div>
            <div className="card"><div className="text-gray-400 text-sm">Demands</div>
              <div className="text-3xl font-bold">{Object.keys(demands).length}</div></div>
          </div>
        )}

        {tab === "tokens" && (
          <div className="space-y-4">
            <div className="card flex gap-2">
              <input className="input" placeholder="Discord token..."
                     value={token} onChange={(e) => setToken(e.target.value)} />
              <button className="btn btn-primary" onClick={addToken}>Add</button>
            </div>
            <div className="space-y-3">
              {clients.map((c) => (
                <TokenCard key={c.index} c={c}
                  onDelete={async () => { await api.removeClient(c.index); refresh(); }} />
              ))}
            </div>
          </div>
        )}

        {tab === "values" && (
          <div className="space-y-4">
            <div className="card flex gap-2">
              <input className="input" placeholder="fruit" value={fFruit} onChange={(e) => setFFruit(e.target.value)} />
              <input className="input" placeholder="value" value={fValue} onChange={(e) => setFValue(e.target.value)} />
              <input className="input" placeholder="emoji (opt)" value={fEmoji} onChange={(e) => setFEmoji(e.target.value)} />
              <button className="btn btn-primary" onClick={addValue}>Set</button>
            </div>
            <div className="card">
              <table className="w-full text-sm">
                <thead className="text-gray-400 text-left">
                  <tr><th>Fruit</th><th>Value</th><th>Demand</th><th /></tr>
                </thead>
                <tbody>
                  {Object.entries(values).map(([f, v]) => (
                    <tr key={f} className="border-t border-border">
                      <td className="py-2 capitalize">{f}</td>
                      <td>{v.toLocaleString()}</td>
                      <td className="text-gray-400">{demands[f] || "—"}</td>
                      <td className="text-right">
                        <button className="btn btn-ghost"
                          onClick={async () => { await api.delValue(f); refresh(); }}>Remove</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "demands" && (
          <div className="space-y-4">
            <div className="card">
              {Object.entries(demands).map(([f, d]) => (
                <div key={f} className="flex justify-between items-center border-b border-border py-2">
                  <div><span className="capitalize font-medium">{f}</span> — <span className="text-gray-400">{d}</span></div>
                  <button className="btn btn-ghost"
                    onClick={async () => { await api.delDemand(f); refresh(); }}>Remove</button>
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
