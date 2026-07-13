import type {
  Account,
  BalanceSnapshot,
  BudgetSettings,
  CashflowEvent,
  CashflowRule,
  Forecast
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {})
    },
    ...options
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `HTTP ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const api = {
  getForecast: () => request<Forecast>("/api/forecast?days=365"),
  getAccounts: () => request<Account[]>("/api/accounts"),
  createAccount: (payload: Partial<Account>) =>
    request<Account>("/api/accounts", { method: "POST", body: JSON.stringify(payload) }),
  updateAccount: (id: string, payload: Partial<Account>) =>
    request<Account>(`/api/accounts/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  getSettings: () => request<BudgetSettings>("/api/settings"),
  updateSettings: (payload: Partial<BudgetSettings>) =>
    request<BudgetSettings>("/api/settings", { method: "PATCH", body: JSON.stringify(payload) }),
  getEvents: () => request<CashflowEvent[]>("/api/cashflows/events"),
  createEvent: (payload: Partial<CashflowEvent>) =>
    request<CashflowEvent>("/api/cashflows/events", { method: "POST", body: JSON.stringify(payload) }),
  deleteEvent: (id: string) =>
    request<void>(`/api/cashflows/events/${id}`, { method: "DELETE" }),
  getRules: () => request<CashflowRule[]>("/api/cashflows/rules"),
  createRule: (payload: Partial<CashflowRule>) =>
    request<CashflowRule>("/api/cashflows/rules", { method: "POST", body: JSON.stringify(payload) }),
  deleteRule: (id: string) =>
    request<void>(`/api/cashflows/rules/${id}`, { method: "DELETE" }),
  simulate: (payload: { scenario_name: string; events: Array<{ name: string; flow_type: string; amount: string; event_date: string }> }) =>
    request("/api/forecast/simulate", { method: "POST", body: JSON.stringify(payload) }),
  getSnapshots: () => request<BalanceSnapshot[]>("/api/balance-snapshots"),
  createSnapshot: (payload: { account_id: string; actual_balance: string; predicted_balance?: string; note?: string }) =>
    request<BalanceSnapshot>("/api/balance-snapshots", { method: "POST", body: JSON.stringify(payload) })
};
