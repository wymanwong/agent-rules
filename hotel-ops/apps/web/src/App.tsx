import { FormEvent, useEffect, useState } from "react";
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
import { CourtesyCallScreen, DndMurConsole, JobsAndPush, LostFoundPanel } from "./dailyOps";
import { LocationMaster, RoomStatusMaster } from "./masters";
import { ConciergeScreen, FmScreen, MapScreen } from "./fm";
import { MatrixScreen } from "./matrix";
import { ArchivesScreen, MessengerScreen, ReportsScreen } from "./reporting";
import {
  CleaningDashboardScreen,
  DutyScreen,
  GuestServicesScreen,
  HomeDashboard,
  IncidentsScreen,
  InspectionChecklistScreen,
} from "./opsSuite";
import { GraphQLConsole } from "./graphqlConsole";
import { PropertySettingsScreen, SearchScreen, StaffDirectory } from "./staffSettings";

type View =
  | "home"
  | "locations"
  | "room-status"
  | "orders"
  | "create-co"
  | "status-console"
  | "room-indicator"
  | "cleaning-dash"
  | "checklist"
  | "dnd-mur"
  | "jobs"
  | "courtesy"
  | "lost-found"
  | "matrix"
  | "duty"
  | "incidents"
  | "guest"
  | "posting"
  | "minibar"
  | "other-svc"
  | "facility"
  | "fm"
  | "concierge"
  | "map"
  | "reports"
  | "messenger"
  | "archives"
  | "staff"
  | "settings"
  | "search"
  | "graphql";

const NAV_GROUPS: Array<{ label: string; items: Array<[View, string]> }> = [
  {
    label: "Cleaning",
    items: [
      ["home", "Home"],
      ["orders", "Orders"],
      ["create-co", "Create CO"],
      ["status-console", "Console"],
      ["room-indicator", "Indicator"],
      ["cleaning-dash", "Dashboard"],
      ["checklist", "Checklist"],
    ],
  },
  {
    label: "Floor ops",
    items: [
      ["dnd-mur", "DND / MUR"],
      ["jobs", "Jobs"],
      ["courtesy", "Courtesy"],
      ["lost-found", "Lost & Found"],
      ["matrix", "Matrix"],
      ["duty", "Duty log"],
      ["incidents", "Incidents"],
    ],
  },
  {
    label: "Guest services",
    items: [
      ["guest", "Guest"],
      ["posting", "Posting"],
      ["minibar", "Minibar"],
      ["other-svc", "Other"],
      ["facility", "Facility"],
    ],
  },
  {
    label: "Property",
    items: [
      ["fm", "FM"],
      ["concierge", "Concierge"],
      ["map", "Map"],
    ],
  },
  {
    label: "Insight",
    items: [
      ["reports", "Reports"],
      ["messenger", "Chat"],
      ["archives", "Archives"],
      ["search", "Search"],
      ["graphql", "GraphQL"],
    ],
  },
  {
    label: "Masters",
    items: [
      ["locations", "Locations"],
      ["room-status", "Room status"],
      ["staff", "Staff"],
      ["settings", "Settings"],
    ],
  },
];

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
        if (!cancelled) {
          setPropertyName(
            session.properties.find((p) => p.id === session.property_id)?.name ?? live.property_name,
          );
        }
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
      <main className="ho-login">
        <form className="ho-login-card" onSubmit={onLogin}>
          <h1 className="ho-brand">HotelOps</h1>
          <p className="ho-muted" style={{ color: "rgba(248,250,252,0.75)" }}>
            Sign in to run today’s floor
          </p>
          <label>
            Email
            <input
              className="ho-input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              type="email"
              autoComplete="username"
              required
            />
          </label>
          <label>
            Password
            <input
              className="ho-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              type="password"
              autoComplete="current-password"
              required
            />
          </label>
          {error ? <p className="ho-error" style={{ color: "#fecaca" }}>{error}</p> : null}
          <button className="ho-btn ho-btn-primary" type="submit" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </main>
    );
  }

  return (
    <div className="ho-app">
      <aside className="ho-sidebar" aria-label="Primary">
        <div className="ho-brand">HotelOps</div>
        {NAV_GROUPS.map((group) => (
          <div className="ho-nav-group" key={group.label}>
            <div className="ho-nav-label">{group.label}</div>
            {group.items.map(([id, label]) => (
              <button
                key={id}
                type="button"
                className="ho-nav-btn"
                aria-current={view === id ? "page" : undefined}
                onClick={() => setView(id)}
              >
                {label}
              </button>
            ))}
          </div>
        ))}
      </aside>

      <header className="ho-header">
        <div>
          <div style={{ fontWeight: 600 }}>{propertyName || "…"}</div>
          <div className="ho-user-meta">
            {session.user.display_name} · {session.user.role}
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
          <label className="ho-property">
            Property
            <select
              className="ho-select"
              style={{ minWidth: "12rem" }}
              value={session.property_id}
              disabled={busy}
              onChange={(e) => onSwitchProperty(e.target.value)}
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
            className="ho-btn ho-btn-ghost"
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

      <div className="ho-main">
        {error ? <p className="ho-error">{error}</p> : null}
        {view === "home" ? (
          <HomeDashboard
            session={session}
            propertyName={propertyName}
            onNavigate={(next) => setView(next as View)}
          />
        ) : null}
        {view === "orders" ? <CleaningOrders session={session} /> : null}
        {view === "create-co" ? (
          <CreateCleaning session={session} onCreated={() => setView("orders")} />
        ) : null}
        {view === "status-console" ? <StatusConsole session={session} /> : null}
        {view === "room-indicator" ? <RoomIndicator session={session} /> : null}
        {view === "cleaning-dash" ? <CleaningDashboardScreen session={session} /> : null}
        {view === "checklist" ? <InspectionChecklistScreen session={session} /> : null}
        {view === "dnd-mur" ? <DndMurConsole session={session} /> : null}
        {view === "jobs" ? <JobsAndPush session={session} /> : null}
        {view === "courtesy" ? <CourtesyCallScreen session={session} /> : null}
        {view === "lost-found" ? <LostFoundPanel session={session} /> : null}
        {view === "matrix" ? <MatrixScreen session={session} /> : null}
        {view === "duty" ? <DutyScreen session={session} /> : null}
        {view === "incidents" ? <IncidentsScreen session={session} /> : null}
        {view === "guest" ? (
          <GuestServicesScreen session={session} kind="guest" title="Guest services" />
        ) : null}
        {view === "posting" ? (
          <GuestServicesScreen session={session} kind="posting" title="Posting" />
        ) : null}
        {view === "minibar" ? (
          <GuestServicesScreen session={session} kind="minibar" title="Minibar" />
        ) : null}
        {view === "other-svc" ? (
          <GuestServicesScreen session={session} kind="other" title="Other services" />
        ) : null}
        {view === "facility" ? (
          <GuestServicesScreen session={session} kind="facility" title="Facility booking" />
        ) : null}
        {view === "fm" ? <FmScreen session={session} /> : null}
        {view === "concierge" ? <ConciergeScreen session={session} /> : null}
        {view === "map" ? <MapScreen session={session} /> : null}
        {view === "reports" ? <ReportsScreen session={session} /> : null}
        {view === "messenger" ? <MessengerScreen session={session} /> : null}
        {view === "archives" ? <ArchivesScreen session={session} /> : null}
        {view === "graphql" ? <GraphQLConsole session={session} /> : null}
        {view === "search" ? <SearchScreen session={session} /> : null}
        {view === "locations" ? <LocationMaster session={session} /> : null}
        {view === "room-status" ? <RoomStatusMaster session={session} /> : null}
        {view === "staff" ? <StaffDirectory session={session} /> : null}
        {view === "settings" ? <PropertySettingsScreen session={session} /> : null}
      </div>
    </div>
  );
}
