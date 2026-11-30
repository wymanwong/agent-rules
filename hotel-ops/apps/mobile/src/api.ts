import { apiBase } from "./auth";
import type { AuthSession, CleaningOrder, RoomIndicatorPage } from "./types";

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

export function fetchMyOrders(session: AuthSession): Promise<CleaningOrder[]> {
  return authed(session, "/api/cleaning/orders?tab=today&assigned_to=me") as Promise<CleaningOrder[]>;
}

export function fetchOrder(session: AuthSession, orderId: string): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${orderId}`) as Promise<CleaningOrder>;
}

export function orderAction(
  session: AuthSession,
  orderId: string,
  action: "start" | "pause" | "resume" | "complete",
): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${orderId}/${action}`, {
    method: "POST",
  }) as Promise<CleaningOrder>;
}

export function fetchRoomIndicator(
  session: AuthSession,
  page: number,
  pageSize = 42,
): Promise<RoomIndicatorPage> {
  return authed(
    session,
    `/api/cleaning/room-indicator?page=${page}&page_size=${pageSize}`,
  ) as Promise<RoomIndicatorPage>;
}

export type SyncResult = {
  results: Array<{ client_id: string; order_id: string; status: string; applied: boolean }>;
};

export function syncOfflineActions(
  session: AuthSession,
  items: Array<{ client_id: string; order_id: string; action: string }>,
): Promise<SyncResult> {
  return authed(session, "/api/cleaning/orders/sync", {
    method: "POST",
    body: JSON.stringify({ items }),
  }) as Promise<SyncResult>;
}

export type JobRow = {
  id: string;
  order_number: string;
  title: string;
  status: string;
  courtesy_call: boolean;
  location_id: string;
};

export function fetchJobs(session: AuthSession): Promise<JobRow[]> {
  return authed(session, "/api/jobs") as Promise<JobRow[]>;
}

export function escalateOrder(session: AuthSession, orderId: string, note: string): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${encodeURIComponent(orderId)}/escalate`, {
    method: "POST",
    body: JSON.stringify({ note }),
  }) as Promise<CleaningOrder>;
}
