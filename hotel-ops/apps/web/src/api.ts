import type { AuthSession } from "./auth";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

export type LocationRow = {
  id: string;
  property_id: string;
  building_id: string;
  building_name: string;
  floor_id: string;
  floor_name: string;
  name: string;
  category: string;
  kind: string;
};

export type RoomStatusRow = {
  code: string;
  name: string;
  active: boolean;
};

export type LocationTree = {
  property_id: string;
  location_count: number;
  buildings: Array<{
    id: string;
    name: string;
    floors: Array<{ id: string; name: string; level: number; location_count: number }>;
  }>;
};

async function authed(session: AuthSession, path: string, init?: RequestInit) {
  const response = await fetch(`${API_BASE}${path}`, {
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

export function fetchLocations(session: AuthSession): Promise<LocationRow[]> {
  return authed(session, "/api/locations") as Promise<LocationRow[]>;
}

export function fetchLocationTree(session: AuthSession): Promise<LocationTree> {
  return authed(session, "/api/locations/tree") as Promise<LocationTree>;
}

export function fetchRoomStatuses(session: AuthSession): Promise<RoomStatusRow[]> {
  return authed(session, "/api/room-status") as Promise<RoomStatusRow[]>;
}

export function setRoomStatusActive(
  session: AuthSession,
  code: string,
  active: boolean,
): Promise<RoomStatusRow> {
  return authed(session, `/api/room-status/${code}`, {
    method: "PATCH",
    body: JSON.stringify({ active }),
  }) as Promise<RoomStatusRow>;
}

export type CleaningService = {
  id: string;
  name: string;
  preset: boolean;
};

export type CleaningOrder = {
  id: string;
  order_number: string;
  property_id: string;
  location_ids: string[];
  location_names: string[];
  service_ids: string[];
  service_names: string[];
  assigned_to: string | null;
  status: string;
  room_status_code: string | null;
  stay_status: string;
  additional_info: string;
  created_at: string;
  started_at: string | null;
  paused_at: string | null;
  completed_at: string | null;
  legal_actions: string[];
};

export type StatusConsoleRow = {
  location_id: string;
  location_name: string;
  building_name: string;
  floor_name: string;
  stay_status: string;
  room_status_code: string | null;
  kind: string;
  open_order_id: string | null;
  open_order_number: string | null;
};

export type RoomIndicatorPage = {
  page: number;
  page_size: number;
  total: number;
  items: Array<{
    location_id: string;
    location_name: string;
    building_name: string;
    floor_name: string;
    category: string;
    room_status_code: string | null;
    stay_status: string;
  }>;
};

export function fetchCleaningServices(session: AuthSession): Promise<CleaningService[]> {
  return authed(session, "/api/cleaning/services") as Promise<CleaningService[]>;
}

export function fetchCleaningOrders(
  session: AuthSession,
  tab: "today" | "open" | "closed",
): Promise<CleaningOrder[]> {
  return authed(session, `/api/cleaning/orders?tab=${tab}`) as Promise<CleaningOrder[]>;
}

export function createCleaningOrder(
  session: AuthSession,
  body: { location_ids: string[]; service_ids: string[]; additional_info?: string },
): Promise<CleaningOrder> {
  return authed(session, "/api/cleaning/orders", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<CleaningOrder>;
}

export function cleaningOrderAction(
  session: AuthSession,
  orderId: string,
  action: "start" | "pause" | "resume" | "complete",
): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${orderId}/${action}`, {
    method: "POST",
  }) as Promise<CleaningOrder>;
}

export function fetchStatusConsole(
  session: AuthSession,
  view: "private" | "common",
): Promise<StatusConsoleRow[]> {
  return authed(session, `/api/cleaning/status-console?view=${view}`) as Promise<StatusConsoleRow[]>;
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
