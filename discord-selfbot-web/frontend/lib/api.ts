const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function req<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export const api = {
  listClients: () => req<any[]>("/api/clients"),
  addClient: (token: string) =>
    req("/api/clients", { method: "POST", body: JSON.stringify({ token }) }),
  removeClient: (index: number) =>
    req(`/api/clients/${index}`, { method: "DELETE" }),
  getValues: () => req<Record<string, number>>("/api/values"),
  setValue: (fruit: string, value: number, emoji?: string) =>
    req("/api/values", { method: "POST", body: JSON.stringify({ fruit, value, emoji }) }),
  delValue: (fruit: string) =>
    req(`/api/values/${encodeURIComponent(fruit)}`, { method: "DELETE" }),
  getDemands: () => req<Record<string, string>>("/api/demands"),
  setDemand: (fruit: string, text: string) =>
    req("/api/demands", { method: "POST", body: JSON.stringify({ fruit, text }) }),
  delDemand: (fruit: string) =>
    req(`/api/demands/${encodeURIComponent(fruit)}`, { method: "DELETE" }),
};
