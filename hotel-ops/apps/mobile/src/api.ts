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
