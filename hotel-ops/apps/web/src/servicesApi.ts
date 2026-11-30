import type { AuthSession } from "./auth";
import { apiBase } from "./config";

async function authed(session: AuthSession, path: string, init?: RequestInit) {
  const response = await fetch(`${apiBase()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.token}`,
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`);
  }
  return response.json();
}

export type ServiceOrder = {
  id: string;
  kind: string;
  title: string;
  guest_name: string;
  location_id: string | null;
  notes: string;
  status: string;
  created_at: string;
};

export type ChecklistItem = {
  id: string;
  label: string;
  passed: boolean | null;
};

export type ChecklistPayload = {
  order_id: string;
  items: ChecklistItem[];
};

export function fetchServiceOrders(
  session: AuthSession,
  kind?: string,
): Promise<ServiceOrder[]> {
  const q = kind ? `?kind=${encodeURIComponent(kind)}` : "";
  return authed(session, `/api/services/orders${q}`) as Promise<ServiceOrder[]>;
}

export function createServiceOrder(
  session: AuthSession,
  body: {
    kind: string;
    title: string;
    guest_name?: string;
    notes?: string;
    location_id?: string;
  },
): Promise<ServiceOrder> {
  return authed(session, "/api/services/orders", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<ServiceOrder>;
}

export function completeServiceOrder(session: AuthSession, orderId: string): Promise<ServiceOrder> {
  return authed(session, `/api/services/orders/${encodeURIComponent(orderId)}/complete`, {
    method: "POST",
  }) as Promise<ServiceOrder>;
}

export function fetchChecklist(session: AuthSession, orderId: string): Promise<ChecklistPayload> {
  return authed(session, `/api/services/checklist/${encodeURIComponent(orderId)}`) as Promise<ChecklistPayload>;
}

export function updateChecklistItem(
  session: AuthSession,
  orderId: string,
  itemId: string,
  passed: boolean,
): Promise<ChecklistPayload> {
  return authed(session, `/api/services/checklist/${encodeURIComponent(orderId)}`, {
    method: "POST",
    body: JSON.stringify({ item_id: itemId, passed }),
  }) as Promise<ChecklistPayload>;
}
