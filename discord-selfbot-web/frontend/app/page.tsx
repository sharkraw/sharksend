"use client";
import { useEffect, useMemo, useState } from "react";
import Sidebar from "@/components/Sidebar";
import TokenCard from "@/components/TokenCard";
import { api, ValueItem } from "@/lib/api";
import {
  Plus,
  Apple,
  Flame,
  ScrollText,
  Activity,
  Users,
  Send,
  Hash,
  RefreshCw,
  Search,
  Gem,
  Star,
  Gamepad2,
} from "lucide-react";

type ItemType = "all" | "physical" | "permanent" | "limited" | "gamepass";
type SortMode = "value_desc" | "value_asc" | "name_asc" | "name_desc" | "updated_desc";

const GAMEPASS_NAMES = new Set([
  "2x mastery", "2x money", "2x boss drops", "2x boss drop",
  "fast boats", "dark blade", "fruit notifier",
  "fruit storage", "+1 fruit storage", "1 fruit storage", "mythical scrolls", "legendary scrolls",
]);

const SKIN_KEYWORDS = [
  "skin", "limited", "frame break", "empyrean", "chromatic", "eclipse",
  "parrot", "doghouse", "vibes", "meme-meme", "rabid", "ravenous",
  "galaxy ", "crimson ", "ember ", "frostbound ", "starlight ", "daydream ",
  "moonstone ", "sundown ", "snow leopard", "runic fiend", "fiend", "werewolf",
  "sadness ", "celestial ", "frustration ", "torment ", "hellfire",
  "matrix ", "requiem ", "glacier ", "topaz ", "bluesteel ",
  "dog blade", "lime blade", "red lightning", "green lightning",
  "yellow lightning", "purple lightning", "super spirit", "arcsteel",
  "divine portal", "azura bomb", "nuclear bomb", "thermite bomb",
  "celebration bomb", "rose quartz", "emerald diamond", "ruby diamond",
  "scarlet ghost",
];

function wikiTitleFor(name: string): string {
  const low = name.toLowerCase().trim();
  if (/dragon\s*\(?east\)?/.test(low)) return "Dragon";
  if (/dragon\s*\(?west\)?/.test(low)) return "Dragon";
  if (/^permanent\s+dragon\s+token$/.test(low) || /^dragon\s+token$/.test(low)) return "Dragon Token";
  const clean = name
    .replace(/^permanent\s+/i, "")
    .replace(/\s*\((east|west|north)\)\s*/i, "")
    .replace(/\b2x\b/gi, "2x")
    .trim();
  const base = clean.replace(/\s*\([^)]*\)\s*/g, "").trim();
  if (/^1 fruit storage$/i.test(base) || /^\+1 fruit storage$/i.test(base)) return "Fruit Storage";
  return base
    .split(/\s+/)
    .map((w) => (w.length > 0 ? w[0].toUpperCase() + w.slice(1) : w))
    .join(" ");
}

function ItemIcon({
  src,
  fallbackSrc,
  alt,
  type,
}: {
  src?: string;
  fallbackSrc?: string;
  alt: string;
  type: "physical" | "permanent" | "limited" | "gamepass";
}) {
  const cleanSrc =
    src && /^https?:\/\//i.test(src) && !/gameful\.com\/media\//i.test(src) ? src : "";
  const [failedPrimary, setFailedPrimary] = useState(false);
  const [failedFallback, setFailedFallback] = useState(false);

  const activeUrl = !failedPrimary && cleanSrc
    ? cleanSrc
    : !failedFallback && fallbackSrc
      ? fallbackSrc
      : "";

  useEffect(() => {
    setFailedPrimary(false);
  }, [cleanSrc]);

  useEffect(() => {
    setFailedFallback(false);
  }, [fallbackSrc]);

  return (
    <div className="w-9 h-9 rounded-lg bg-black/30 border border-border/60 flex items-center justify-center overflow-hidden pointer-events-none select-none">
      {activeUrl ? (
        <img
          src={activeUrl}
          alt={alt}
          draggable={false}
          referrerPolicy="no-referrer"
          className="w-8 h-8 object-contain pointer-events-none select-none"
          onError={() => {
            if (!failedPrimary && cleanSrc) setFailedPrimary(true);
            else setFailedFallback(true);
          }}
        />
      ) : type === "permanent" ? (
        <Gem size={16} className="text-purple-300" />
      ) : type === "gamepass" ? (
        <Gamepad2 size={16} className="text-cyan-300" />
      ) : type === "limited" ? (
        <Star size={16} className="text-amber-300" />
      ) : (
        <Apple size={16} className="text-emerald-300" />
      )}
    </div>
  );
}

function inferType(name: string, info: ValueItem): "physical" | "permanent" | "limited" | "gamepass" {
  const low = name.toLowerCase().trim();
  const cat = (info.category || "").toLowerCase();
  const reason = (info.reason || "").toLowerCase();
  if (cat.includes("gamepass") || cat.includes("game pass") || GAMEPASS_NAMES.has(low) || low.startsWith("2x ")) return "gamepass";
  if (low.includes("permanent") || low.startsWith("perm ")) return "permanent";
  if (cat.includes("skin") || cat.includes("limited") || reason.includes("skin") || SKIN_KEYWORDS.some((kw) => low.includes(kw))) return "limited";
  const t = (info.type || "").toLowerCase();
  if (t === "physical" || t === "permanent" || t === "limited" || t === "gamepass") return t;
  return "physical";
}

function compactValue(v: number): string {
  const n = Number(v || 0);
  if (Math.abs(n) >= 1_000_000_000_000) return `${(n / 1_000_000_000_000).toFixed(2).replace(/\.?0+$/, "")}T`;
  if (Math.abs(n) >= 1_000_000_000) return `${(n / 1_000_000_000).toFixed(2).replace(/\.?0+$/, "")}B`;
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toFixed(2).replace(/\.?0+$/, "")}M`;
  if (Math.abs(n) >= 1_000) return `${(n / 1_000).toFixed(1).replace(/\.?0+$/, "")}K`;
  return n.toLocaleString();
}

function formatTrend(info: ValueItem) {
  const raw = info.trend_label || (typeof info.trend === "string" ? info.trend : "");
  if (raw && raw.trim()) {
    const low = raw.toLowerCase();
    // Use the newest state when showing transitions like "Unstable → Rising"
    const tail = low.includes("→") ? low.split("→").pop()!.trim() : low;
    let cls = "bg-white/10 text-gray-200 border-white/15";
    if (/(overpaid|rising|increasing|hype|hyped)/.test(tail)) {
      cls = "bg-ok/15 text-ok border-ok/30";
    } else if (/(declining|lowering|decreasing|dropping|underpaid)/.test(tail)) {
      cls = "bg-danger/15 text-danger border-danger/30";
    } else if (/(unstable|fluctuating)/.test(tail)) {
      cls = "bg-yellow-500/15 text-yellow-300 border-yellow-500/30";
    } else if (/stable/.test(tail)) {
      cls = "bg-sky-500/15 text-sky-300 border-sky-500/30";
    }
    return (
      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
        {raw}
      </span>
    );
  }
  if (typeof info.trend === "number" && info.trend !== 0) {
    return info.trend > 0 ? (
      <span className="text-ok text-xs font-medium">▲ +{info.trend.toLocaleString()}</span>
    ) : (
      <span className="text-danger text-xs font-medium">▼ {info.trend.toLocaleString()}</span>
    );
  }
  return <span className="text-gray-500">—</span>;
}

function typeBadge(t: "physical" | "permanent" | "limited" | "gamepass") {
  if (t === "permanent") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-purple-500/15 text-purple-300 border border-purple-500/30">
        <Gem size={10} /> Permanent
      </span>
    );
  }
  if (t === "gamepass") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
        <Gamepad2 size={10} /> Gamepass
      </span>
    );
  }
  if (t === "limited") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/30">
        <Star size={10} /> Limited
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
      <Apple size={10} /> Physical
    </span>
  );
}

function displayName(raw: string) {
  return raw
    .replace(/\bpermanent\b/i, "Permanent")
    .replace(/\b2x\b/gi, "2X");
}

export default function Page() {
  const [tab, setTab] = useState("dashboard");
  const [clients, setClients] = useState<any[]>([]);
  const [valuesMap, setValuesMap] = useState<Record<string, ValueItem>>({});
  const [demands, setDemands] = useState<Record<string, string>>({});
  const [token, setToken] = useState("");
  const [dFruit, setDFruit] = useState("");
  const [dText, setDText] = useState("");
  const [logs, setLogs] = useState<Record<string, string[]>>({});
  const [syncStatus, setSyncStatus] = useState<any>({});
  const [syncing, setSyncing] = useState(false);
  const [wikiIcons, setWikiIcons] = useState<Record<string, string>>({});

  // Fruit Values filters
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<ItemType>("all");
  const [sortMode, setSortMode] = useState<SortMode>("value_desc");

  const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const refresh = async () => {
    try {
      setClients(await api.listClients());
      const vals = await api.getValues();
      setValuesMap(vals.values || vals.auto || {});
      setDemands(await api.getDemands());
      const st = await fetch(`${BASE}/api/sync/status`).then((r) => r.json()).catch(() => ({}));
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
      try {
        setLogs(JSON.parse(e.data));
      } catch {}
    };
    return () => ws.close();
  }, []);

  useEffect(() => {
    const names = Object.keys(valuesMap);
    if (!names.length) return;
    const titles = Array.from(new Set(names.map(wikiTitleFor))).filter(
      (t) => t && !wikiIcons[t.toLowerCase()]
    );
    if (!titles.length) return;
    let cancelled = false;
    (async () => {
      const next: Record<string, string> = {};
      for (let i = 0; i < titles.length; i += 40) {
        const chunk = titles.slice(i, i + 40);
        try {
          const url =
            "https://blox-fruits.fandom.com/api.php?origin=*&action=query&prop=pageimages&pithumbsize=128&redirects=1&format=json&titles=" +
            encodeURIComponent(chunk.join("|"));
          const res = await fetch(url);
          if (!res.ok) continue;
          const data = await res.json();
          const pages = data?.query?.pages || {};
          const redirects: Record<string, string> = {};
          for (const r of data?.query?.redirects || []) {
            if (r?.from && r?.to) redirects[r.to.toLowerCase()] = r.from.toLowerCase();
          }
          for (const pg of Object.values<any>(pages)) {
            const src = pg?.thumbnail?.source;
            const title = (pg?.title || "").toLowerCase();
            if (src && title) {
              next[title] = src;
              if (redirects[title]) next[redirects[title]] = src;
            }
          }
        } catch {}
      }
      // Second pass: fetch via generator=search for any missing titles (handles disambiguations like Dragon)
      const missing = titles.filter((t) => !next[t.toLowerCase()] && !wikiIcons[t.toLowerCase()]);
      for (const title of missing.slice(0, 30)) {
        try {
          const sUrl =
            "https://blox-fruits.fandom.com/api.php?origin=*&action=query&generator=search&gsrsearch=" +
            encodeURIComponent(title === "Dragon" ? "Dragon Fruit Blox Fruits" : title) +
            "&gsrlimit=3&prop=pageimages&pithumbsize=128&format=json";
          const sRes = await fetch(sUrl);
          if (!sRes.ok) continue;
          const sData = await sRes.json();
          const sPages = Object.values<any>(sData?.query?.pages || {});
          const withImg = sPages.find((p) => p?.thumbnail?.source);
          if (withImg?.thumbnail?.source) {
            next[title.toLowerCase()] = withImg.thumbnail.source;
          }
        } catch {}
      }
      if (!cancelled && Object.keys(next).length) {
        setWikiIcons((prev) => ({ ...prev, ...next }));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [valuesMap]);

  const addToken = async () => {
    if (!token.trim()) return;
    await api.addClient(token.trim());
    setToken("");
    refresh();
  };

  const triggerSync = async () => {
    if (syncing) return;
    setSyncing(true);
    try {
      await fetch(`${BASE}/api/sync`, { method: "POST" });
      await refresh();
    } finally {
      setSyncing(false);
    }
  };

  const addDemand = async () => {
    if (!dFruit || !dText) return;
    await fetch(`${BASE}/api/demands`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ fruit: dFruit.toLowerCase(), text: dText }),
    });
    setDFruit("");
    setDText("");
    refresh();
  };

  const allEntries = useMemo(() => {
    return Object.entries(valuesMap).map(([name, info]) => ({
      name,
      info,
      type: inferType(name, info),
      numericValue: Number(info.value || 0),
    }));
  }, [valuesMap]);

  const counts = useMemo(() => {
    let physical = 0;
    let permanent = 0;
    let limited = 0;
    let gamepass = 0;
    for (const e of allEntries) {
      if (e.type === "permanent") permanent++;
      else if (e.type === "gamepass") gamepass++;
      else if (e.type === "limited") limited++;
      else physical++;
    }
    return { all: allEntries.length, physical, permanent, limited, gamepass };
  }, [allEntries]);

  const filteredEntries = useMemo(() => {
    const q = search
      .trim()
      .toLowerCase()
      .replace(/\bperm\b/g, "permanent")
      .replace(/\bphys\b/g, "physical");

    const list = allEntries.filter((e) => {
      if (typeFilter !== "all" && e.type !== typeFilter) return false;
      if (!q) return true;
      const n = e.name.toLowerCase();
      const cat = (e.info.category || "").toLowerCase();
      const terms = q.split(/\s+/).filter(Boolean);
      return terms.every((t) => n.includes(t) || cat.includes(t));
    });

    list.sort((a, b) => {
      if (sortMode === "value_asc") {
        const az = a.numericValue > 0 ? 0 : 1;
        const bz = b.numericValue > 0 ? 0 : 1;
        if (az !== bz) return az - bz;
        return a.numericValue - b.numericValue || a.name.localeCompare(b.name);
      }
      if (sortMode === "name_asc") return a.name.localeCompare(b.name);
      if (sortMode === "name_desc") return b.name.localeCompare(a.name);
      if (sortMode === "updated_desc") {
        return (b.info.updated || 0) - (a.info.updated || 0) || b.numericValue - a.numericValue;
      }
      return b.numericValue - a.numericValue || a.name.localeCompare(b.name);
    });

    return list;
  }, [allEntries, search, typeFilter, sortMode]);

  const totalActiveSenders = clients.reduce((sum, c) => sum + (c.senders_active || 0), 0);
  const readyClients = clients.filter((c) => c.ready).length;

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
                <div className="flex items-center gap-2 text-gray-400 text-sm"><Apple size={15} /> Physical</div>
                <div className="text-3xl font-bold mt-2">{counts.physical}</div>
              </div>
              <div className="card">
                <div className="flex items-center gap-2 text-gray-400 text-sm"><Gem size={15} /> Perm / Limited</div>
                <div className="text-3xl font-bold mt-2">{counts.permanent + counts.limited}</div>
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
            <div className="card flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3 text-sm">
                <button
                  onClick={triggerSync}
                  disabled={syncing}
                  className="btn btn-primary flex items-center gap-2 disabled:opacity-60"
                >
                  <RefreshCw size={14} className={syncing ? "animate-spin" : ""} />
                  {syncing ? "Syncing..." : "Sync Values Now"}
                </button>
                <span className="text-gray-400 text-xs">
                  {syncStatus.time
                    ? `Last sync: ${new Date(syncStatus.time * 1000).toLocaleTimeString()} (${counts.all} items)`
                    : "Never synced"}
                </span>
              </div>
              <div className="text-xs text-gray-500">
                Showing {filteredEntries.length} of {counts.all}
              </div>
            </div>

            <div className="card space-y-3">
              <div className="flex flex-wrap items-center gap-3">
                <div className="relative flex-1 min-w-[220px]">
                  <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
                  <input
                    className="input w-full !pl-10"
                    style={{ paddingLeft: "2.5rem" }}
                    placeholder="Search fruits, perm portal, 2x boss drops..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <select
                  className="input w-auto min-w-[180px]"
                  value={sortMode}
                  onChange={(e) => setSortMode(e.target.value as SortMode)}
                >
                  <option value="value_desc">Value: High to Low</option>
                  <option value="value_asc">Value: Low to High</option>
                  <option value="name_asc">Name: A to Z</option>
                  <option value="name_desc">Name: Z to A</option>
                  <option value="updated_desc">Recently Updated</option>
                </select>
              </div>

              <div className="flex flex-wrap gap-2">
                {(
                  [
                    ["all", `All (${counts.all})`],
                    ["physical", `🍎 Physical (${counts.physical})`],
                    ["permanent", `💎 Permanent (${counts.permanent})`],
                    ["limited", `⭐ Limiteds (${counts.limited})`],
                    ["gamepass", `🎮 Gamepasses (${counts.gamepass})`],
                  ] as [ItemType, string][]
                ).map(([key, label]) => (
                  <button
                    key={key}
                    onClick={() => setTypeFilter(key)}
                    className={`px-3.5 py-1.5 rounded-lg text-xs font-medium border transition ${
                      typeFilter === key
                        ? "bg-accent/20 text-accent border-accent"
                        : "bg-panel2 border-border text-gray-400 hover:text-gray-200"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <div className="card overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-gray-400 text-left text-xs uppercase tracking-wider">
                  <tr>
                    <th className="pb-2">Icon</th>
                    <th className="pb-2">Item</th>
                    <th className="pb-2">Type</th>
                    <th className="pb-2">Value</th>
                    <th className="pb-2">Trend</th>
                    <th className="pb-2">Demand</th>
                    <th className="pb-2">Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredEntries.length === 0 ? (
                    <tr className="border-t border-border">
                      <td colSpan={7} className="py-8 text-center text-gray-500">
                        No matching items found.
                      </td>
                    </tr>
                  ) : (
                    filteredEntries.map(({ name, info, type, numericValue }) => (
                      <tr key={name} className="border-t border-border hover:bg-white/[0.02]">
                        <td className="py-2.5 w-12">
                          <ItemIcon
                            src={info.icon}
                            fallbackSrc={wikiIcons[wikiTitleFor(name).toLowerCase()]}
                            alt={displayName(name)}
                            type={type}
                          />
                        </td>
                        <td className="py-2.5">
                          <div className="capitalize font-medium text-gray-100">{displayName(name)}</div>
                        </td>
                        <td className="py-2.5">{typeBadge(type)}</td>
                        <td className="py-2.5 font-mono">
                          {numericValue > 0 ? (
                            <div>
                              <span className="font-semibold text-gray-100">{compactValue(numericValue)}</span>
                              <div className="text-[11px] text-gray-500">{numericValue.toLocaleString()}</div>
                            </div>
                          ) : (
                            <span className="text-gray-500">0</span>
                          )}
                        </td>
                        <td className="py-2.5">{formatTrend(info)}</td>
                        <td className="py-2.5 text-gray-300">{info.demand || "—"}</td>
                        <td className="py-2.5 text-gray-500 text-xs whitespace-nowrap">
                          {info.updated ? new Date(info.updated * 1000).toLocaleTimeString() : "—"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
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
