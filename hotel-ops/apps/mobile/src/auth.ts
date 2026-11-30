import AsyncStorage from "@react-native-async-storage/async-storage";
import type { AuthSession } from "./types";

const STORAGE_KEY = "hotelops.session";

/** Session timeout is OFF for floor attendants (plan PR-06). */
export const SESSION_TIMEOUT_MS = 0;

const API_BASE = process.env.EXPO_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

export function apiBase(): string {
  return API_BASE;
}

export async function loadSession(): Promise<AuthSession | null> {
  const raw = await AsyncStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthSession;
  } catch {
    return null;
  }
}

export async function saveSession(session: AuthSession): Promise<void> {
  await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export async function clearSession(): Promise<void> {
  await AsyncStorage.removeItem(STORAGE_KEY);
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
  await saveSession(session);
  return session;
}
