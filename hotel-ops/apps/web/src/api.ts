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
