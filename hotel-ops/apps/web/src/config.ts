/** API origin: Vite dev defaults to local uvicorn; production build uses same origin. */
export function apiBase(): string {
  const fromEnv = import.meta.env.VITE_API_BASE as string | undefined;
  if (fromEnv != null && fromEnv !== "") return fromEnv.replace(/\/$/, "");
  if (import.meta.env.DEV) return "http://127.0.0.1:8000";
  return "";
}

export function wsBase(): string {
  const http = apiBase();
  if (http) return http.replace(/^http/, "ws");
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}`;
}
