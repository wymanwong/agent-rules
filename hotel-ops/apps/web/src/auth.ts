export type Role = "attendant" | "inspector" | "supervisor" | "admin";

export type Property = {
  id: string;
  name: string;
};

export type AuthUser = {
  id: string;
  email: string;
  display_name: string;
  role: Role;
};

export type AuthSession = {
  token: string;
  refresh_token: string;
  property_id: string;
  user: AuthUser;
  properties: Property[];
};

const STORAGE_KEY = "hotelops.session";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

export function loadSession(): AuthSession | null {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthSession;
  } catch {
    return null;
  }
}

export function saveSession(session: AuthSession): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  localStorage.removeItem(STORAGE_KEY);
}

export async function authenticate(email: string, password: string): Promise<AuthSession> {
  const response = await fetch(`${API_BASE}/api/security/authenticate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) {
    throw new Error("Invalid email or password");
  }
  const session = (await response.json()) as AuthSession;
  saveSession(session);
  return session;
}

export async function switchProperty(session: AuthSession, propertyId: string): Promise<AuthSession> {
  const response = await fetch(`${API_BASE}/api/session/property/${propertyId}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${session.token}` },
  });
  if (!response.ok) {
    throw new Error("Could not switch property");
  }
  const next = (await response.json()) as AuthSession;
  saveSession(next);
  return next;
}

export async function fetchSession(token: string): Promise<{ property_name: string; user: AuthUser }> {
  const response = await fetch(`${API_BASE}/api/session`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new Error("Session expired");
  }
  return response.json() as Promise<{ property_name: string; user: AuthUser }>;
}
