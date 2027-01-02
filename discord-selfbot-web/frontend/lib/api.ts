const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function req<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export type ValueItem = {
  icon?: string;
  value: number;
  trend?: string | number;
  trend_label?: string;
  demand?: string;
  reason?: string;
  type?: "physical" | "permanent" | "limited";
  category?: string;
  updated?: number;
};

export type ValuesQuery = {
  q?: string;
  type?: "all" | "physical" | "permanent" | "limited";
  sort?: "value_desc" | "value_asc" | "name_asc" | "name_desc" | "updated_desc";
};

export const api = {
  listClients: () => req<any[]>("/api/clients"),
  addClient: (token: string) =>
    req("/api/clients", { method: "POST", body: JSON.stringify({ token }) }),
  removeClient: (index: number) =>
    req(`/api/clients/${index}`, { method: "DELETE" }),
  getValues: (params?: ValuesQuery) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set("q", params.q);
    if (params?.type && params.type !== "all") qs.set("type", params.type);
    if (params?.sort) qs.set("sort", params.sort);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return req<{ values?: Record<string, ValueItem>; auto?: Record<string, ValueItem>; manual?: Record<string, any> }>(
      `/api/values${suffix}`
    );
  },
  getDemands: () => req<Record<string, string>>("/api/demands"),
  setDemand: (fruit: string, text: string) =>
    req("/api/demands", { method: "POST", body: JSON.stringify({ fruit, text }) }),
  delDemand: (fruit: string) =>
    req(`/api/demands/${encodeURIComponent(fruit)}`, { method: "DELETE" }),
};
