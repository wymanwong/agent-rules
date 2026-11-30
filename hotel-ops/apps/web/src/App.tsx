import { FormEvent, useEffect, useState, type CSSProperties } from "react";
import {
  AuthSession,
  authenticate,
  clearSession,
  fetchSession,
  loadSession,
  switchProperty,
} from "./auth";
import {
  CleaningOrders,
  CreateCleaning,
  RoomIndicator,
  StatusConsole,
} from "./cleaning";
import { DndMurConsole, JobsAndPush, LostFoundPanel } from "./dailyOps";
import { LocationMaster, RoomStatusMaster } from "./masters";
import { ConciergeScreen, FmScreen, MapScreen } from "./fm";
import { MatrixScreen } from "./matrix";
import { ArchivesScreen, MessengerScreen, ReportsScreen } from "./reporting";

type View =
  | "home"
  | "locations"
  | "room-status"
  | "orders"
  | "create-co"
  | "status-console"
  | "room-indicator"
  | "dnd-mur"
  | "jobs"
  | "lost-found"
  | "matrix"
  | "fm"
  | "concierge"
  | "map"
  | "reports"
  | "messenger"
  | "archives";

const shellStyle: CSSProperties = {
  minHeight: "100vh",
  margin: 0,
  fontFamily: "'IBM Plex Sans', 'Segoe UI', sans-serif",
  background: "linear-gradient(160deg, #0f1c1a 0%, #1a3a36 42%, #245b4e 100%)",
  color: "#f2f7f5",
};

export function App() {
  const [session, setSession] = useState<AuthSession | null>(() => loadSession());
  const [propertyName, setPropertyName] = useState<string>("");
  const [view, setView] = useState<View>("home");
  const [email, setEmail] = useState("supervisor@example.com");
  const [password, setPassword] = useState("password");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!session) {
      setPropertyName("");
      return;
    }
    let cancelled = false;
    fetchSession(session.token)
      .then((live) => {
        if (!cancelled) setPropertyName(
          session.properties.find((p) => p.id === session.property_id)?.name ?? live.property_name,
        );
      })
      .catch(() => {
        if (!cancelled) {
          clearSession();
          setSession(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onLogin(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const next = await authenticate(email, password);
      setSession(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  async function onSwitchProperty(propertyId: string) {
    if (!session) return;
    setBusy(true);
    setError(null);
    try {
      const next = await switchProperty(session, propertyId);
      setSession(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Switch failed");
    } finally {
      setBusy(false);
    }
  }

  if (!session) {
    return (
      <main style={{ ...shellStyle, display: "grid", placeItems: "center" }}>
        <form
          onSubmit={onLogin}
          style={{
            width: "min(420px, 92vw)",
            display: "grid",
            gap: "0.85rem",
            padding: "1.5rem",
            background: "rgba(8, 18, 16, 0.55)",
            border: "1px solid rgba(242, 247, 245, 0.12)",
          }}
        >
          <h1
            style={{
              fontFamily: "'IBM Plex Serif', Georgia, serif",
              margin: 0,
              fontSize: "2rem",
            }}
          >
            HotelOps
          </h1>
          <p style={{ margin: 0, opacity: 0.75 }}>Sign in to a property</p>
          <label style={{ display: "grid", gap: "0.35rem" }}>
            Email
            <input
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              type="email"
              required
              style={inputStyle}
            />
          </label>
          <label style={{ display: "grid", gap: "0.35rem" }}>
            Password
            <input
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              type="password"
              required
              style={inputStyle}
            />
          </label>
          {error ? <p style={{ margin: 0, color: "#ffb4a8" }}>{error}</p> : null}
          <button type="submit" disabled={busy} style={buttonStyle}>
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </main>
    );
  }

  return (
    <main style={shellStyle}>
      <header
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "1rem",
          padding: "1rem 1.25rem",
          borderBottom: "1px solid rgba(242, 247, 245, 0.12)",
          background: "rgba(8, 18, 16, 0.35)",
        }}
      >
        <div>
          <div style={{ fontFamily: "'IBM Plex Serif', Georgia, serif", fontSize: "1.35rem" }}>
            HotelOps
          </div>
          <div style={{ opacity: 0.75, fontSize: "0.9rem" }}>
            {session.user.display_name} · {session.user.role}
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
          <nav style={{ display: "flex", gap: "0.4rem" }}>
            {(
              [
                ["home", "Home"],
                ["orders", "Orders"],
                ["create-co", "Create CO"],
                ["status-console", "Console"],
                ["room-indicator", "Indicator"],
                ["dnd-mur", "DND/MUR"],
                ["jobs", "Jobs"],
                ["lost-found", "L&F"],
                ["matrix", "Matrix"],
                ["fm", "FM"],
                ["concierge", "Concierge"],
                ["map", "Map"],
                ["reports", "Reports"],
                ["messenger", "Chat"],
                ["archives", "Archives"],
                ["locations", "Locations"],
                ["room-status", "Room status"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setView(id)}
                style={{
                  ...buttonStyle,
                  background: view === id ? "#f2f7f5" : "transparent",
                  color: view === id ? "#10241f" : "#f2f7f5",
                }}
              >
                {label}
              </button>
            ))}
          </nav>
          <label style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            Property
            <select
              value={session.property_id}
              disabled={busy}
              onChange={(e) => onSwitchProperty(e.target.value)}
              style={{ ...inputStyle, minWidth: "12rem" }}
            >
              {session.properties.map((property) => (
                <option key={property.id} value={property.id}>
                  {property.name}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            style={buttonStyle}
            onClick={() => {
              clearSession();
              setSession(null);
              setView("home");
            }}
          >
            Sign out
          </button>
        </div>
      </header>
      {view === "home" ? (
        <section style={{ display: "grid", placeItems: "center", minHeight: "70vh" }}>
          <div style={{ textAlign: "center" }}>
            <h1 style={{ fontFamily: "'IBM Plex Serif', Georgia, serif", fontSize: "2.5rem", margin: 0 }}>
              {propertyName || "…"}
            </h1>
            <p style={{ opacity: 0.78 }}>Signed-in shell · run the daily cleaning loop</p>
            {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
          </div>
        </section>
      ) : null}
      {view === "orders" ? <CleaningOrders session={session} /> : null}
      {view === "create-co" ? (
        <CreateCleaning session={session} onCreated={() => setView("orders")} />
      ) : null}
      {view === "status-console" ? <StatusConsole session={session} /> : null}
      {view === "room-indicator" ? <RoomIndicator session={session} /> : null}
      {view === "dnd-mur" ? <DndMurConsole session={session} /> : null}
      {view === "jobs" ? <JobsAndPush session={session} /> : null}
      {view === "lost-found" ? <LostFoundPanel session={session} /> : null}
      {view === "matrix" ? <MatrixScreen session={session} /> : null}
      {view === "fm" ? <FmScreen session={session} /> : null}
      {view === "concierge" ? <ConciergeScreen session={session} /> : null}
      {view === "map" ? <MapScreen session={session} /> : null}
      {view === "reports" ? <ReportsScreen session={session} /> : null}
      {view === "messenger" ? <MessengerScreen session={session} /> : null}
      {view === "archives" ? <ArchivesScreen session={session} /> : null}
      {view === "locations" ? <LocationMaster session={session} /> : null}
      {view === "room-status" ? <RoomStatusMaster session={session} /> : null}
    </main>
  );
}

const inputStyle: CSSProperties = {
  padding: "0.55rem 0.7rem",
  borderRadius: 0,
  border: "1px solid rgba(242, 247, 245, 0.25)",
  background: "rgba(255,255,255,0.06)",
  color: "#f2f7f5",
  font: "inherit",
};

const buttonStyle: CSSProperties = {
  padding: "0.6rem 0.9rem",
  border: "1px solid rgba(242, 247, 245, 0.35)",
  background: "#f2f7f5",
  color: "#10241f",
  font: "inherit",
  cursor: "pointer",
};
