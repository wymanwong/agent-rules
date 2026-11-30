import { FormEvent, useEffect, useState } from "react";
import type { AuthSession } from "./auth";
import { apiBase } from "./config";
import { buttonStyle, panel, tdStyle, thStyle } from "./ui";
import {
  CleaningOrder,
  CleaningService,
  LocationRow,
  RoomIndicatorPage,
  StatusConsoleRow,
  cleaningOrderAction,
  createCleaningOrder,
  escalateCleaningOrder,
  fetchCleaningOrders,
  reassignCleaningOrder,
  fetchCleaningServices,
  fetchLocations,
  fetchRoomIndicator,
  fetchStatusConsole,
  setStayStatus,
} from "./api";


type Tab = "today" | "open" | "closed";

export function CleaningOrders({ session }: { session: AuthSession }) {
  const [tab, setTab] = useState<Tab>("today");
  const [orders, setOrders] = useState<CleaningOrder[]>([]);
  const [staff, setStaff] = useState<Array<{ id: string; display_name: string }>>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function reload(nextTab = tab) {
    const rows = await fetchCleaningOrders(session, nextTab);
    setOrders(rows);
  }

  useEffect(() => {
    let cancelled = false;
    fetchCleaningOrders(session, tab)
      .then((rows) => {
        if (!cancelled) setOrders(rows);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load orders");
      });
    return () => {
      cancelled = true;
    };
  }, [session, tab]);

  useEffect(() => {
    let cancelled = false;
    fetch(`${apiBase()}/api/staff`, {
      headers: { Authorization: `Bearer ${session.token}` },
    })
      .then(async (res) => {
        if (!res.ok) return [];
        return res.json();
      })
      .then((rows: Array<{ id: string; display_name: string }>) => {
        if (!cancelled) setStaff(rows);
      })
      .catch(() => {
        if (!cancelled) setStaff([]);
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onAction(orderId: string, action: "start" | "pause" | "resume" | "complete") {
    setBusyId(orderId);
    setError(null);
    try {
      await cleaningOrderAction(session, orderId, action);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Cleaning Orders</h2>
      <div style={{ display: "flex", gap: "0.4rem", marginBottom: "1rem" }}>
        {(["today", "open", "closed"] as const).map((id) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            style={{
              ...buttonStyle,
              background: tab === id ? "var(--color-primary)" : "var(--color-muted)",
              color: tab === id ? "var(--color-on-primary)" : "var(--color-foreground)",
            }}
          >
            {id[0].toUpperCase() + id.slice(1)}
          </button>
        ))}
      </div>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <div style={{ overflow: "auto", maxHeight: "60vh", border: "1px solid rgba(242,247,245,0.15)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
          <thead>
            <tr>
              {["Order", "Locations", "Services", "Status", "Room", "Actions"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {orders.map((order) => (
              <tr key={order.id}>
                <td style={tdStyle}>{order.order_number}</td>
                <td style={tdStyle}>{order.location_names.join(", ")}</td>
                <td style={tdStyle}>{order.service_names.join(", ")}</td>
                <td style={tdStyle}>{order.status}</td>
                <td style={tdStyle}>{order.room_status_code ?? "—"}</td>
                <td style={tdStyle}>
                  <div style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap" }}>
                    {(["start", "pause", "resume", "complete"] as const)
                      .filter((a) => order.legal_actions.includes(a))
                      .map((action) => (
                        <button
                          key={action}
                          type="button"
                          disabled={busyId === order.id}
                          onClick={() => onAction(order.id, action)}
                          style={buttonStyle}
                        >
                          {action}
                        </button>
                      ))}
                    {order.status !== "COMPLETE" && order.status !== "CANCELLED" ? (
                      <select
                        className="ho-select"
                        value={order.assigned_to ?? ""}
                        onChange={async (e) => {
                          const next = e.target.value;
                          if (!next) return;
                          setBusyId(order.id);
                          setError(null);
                          try {
                            await reassignCleaningOrder(session, order.id, next);
                            await reload();
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Reassign failed");
                          } finally {
                            setBusyId(null);
                          }
                        }}
                      >
                        <option value="">Assign</option>
                        {staff.map((person) => (
                          <option key={person.id} value={person.id}>
                            {person.display_name}
                          </option>
                        ))}
                      </select>
                    ) : null}
                    {order.status !== "COMPLETE" && order.status !== "CANCELLED" ? (
                      <button
                        type="button"
                        disabled={busyId === order.id}
                        style={buttonStyle}
                        onClick={async () => {
                          setBusyId(order.id);
                          setError(null);
                          try {
                            await escalateCleaningOrder(session, order.id, "Supervisor follow-up requested");
                            await reload();
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Escalate failed");
                          } finally {
                            setBusyId(null);
                          }
                        }}
                      >
                        escalate
                      </button>
                    ) : null}
                  </div>
                </td>
              </tr>
            ))}
            {orders.length === 0 ? (
              <tr>
                <td style={tdStyle} colSpan={6}>
                  No orders in this tab
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function CreateCleaning({
  session,
  onCreated,
}: {
  session: AuthSession;
  onCreated?: () => void;
}) {
  const [locations, setLocations] = useState<LocationRow[]>([]);
  const [services, setServices] = useState<CleaningService[]>([]);
  const [selectedLocs, setSelectedLocs] = useState<string[]>([]);
  const [selectedSvcs, setSelectedSvcs] = useState<string[]>([]);
  const [info, setInfo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchLocations(session), fetchCleaningServices(session)])
      .then(([locs, svcs]) => {
        if (!cancelled) {
          setLocations(locs.slice(0, 40));
          setServices(svcs);
          const daily = svcs.find((s) => s.preset);
          if (daily) setSelectedSvcs([daily.id]);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  function toggle(list: string[], id: string, setter: (next: string[]) => void) {
    setter(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const order = await createCleaningOrder(session, {
        location_ids: selectedLocs,
        service_ids: selectedSvcs,
        additional_info: info,
      });
      setMessage(`Created ${order.order_number}`);
      setSelectedLocs([]);
      onCreated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Create Cleaning</h2>
      <form onSubmit={onSubmit} style={{ display: "grid", gap: "1rem" }}>
        <fieldset style={{ border: "1px solid rgba(242,247,245,0.2)", padding: "0.75rem" }}>
          <legend>Locations</legend>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(7rem,1fr))", gap: "0.35rem" }}>
            {locations.map((loc) => (
              <label key={loc.id} style={{ display: "flex", gap: "0.35rem", alignItems: "center" }}>
                <input
                  type="checkbox"
                  checked={selectedLocs.includes(loc.id)}
                  onChange={() => toggle(selectedLocs, loc.id, setSelectedLocs)}
                />
                {loc.name}
              </label>
            ))}
          </div>
        </fieldset>
        <fieldset style={{ border: "1px solid rgba(242,247,245,0.2)", padding: "0.75rem" }}>
          <legend>Services</legend>
          {services.map((svc) => (
            <label key={svc.id} style={{ display: "flex", gap: "0.45rem", alignItems: "center", marginBottom: "0.35rem" }}>
              <input
                type="checkbox"
                checked={selectedSvcs.includes(svc.id)}
                onChange={() => toggle(selectedSvcs, svc.id, setSelectedSvcs)}
              />
              {svc.name}
              {svc.preset ? " (preset)" : ""}
            </label>
          ))}
        </fieldset>
        <label style={{ display: "grid", gap: "0.35rem" }}>
          Additional info
          <input
            value={info}
            onChange={(e) => setInfo(e.target.value)}
            style={{
              padding: "0.55rem 0.7rem",
              border: "1px solid rgba(242,247,245,0.25)",
              background: "var(--color-card)",
              color: "var(--color-foreground)",
              font: "inherit",
            }}
          />
        </label>
        {error ? <p style={{ color: "var(--color-destructive)", margin: 0 }}>{error}</p> : null}
        {message ? <p style={{ color: "#b8f0c8", margin: 0 }}>{message}</p> : null}
        <button
          type="submit"
          disabled={busy || selectedLocs.length === 0 || selectedSvcs.length === 0}
          style={buttonStyle}
        >
          {busy ? "Creating…" : "Create order"}
        </button>
      </form>
    </section>
  );
}

export function StatusConsole({ session }: { session: AuthSession }) {
  const [view, setView] = useState<"private" | "common">("private");
  const [rows, setRows] = useState<StatusConsoleRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function reload(nextView = view) {
    setRows(await fetchStatusConsole(session, nextView));
  }

  useEffect(() => {
    let cancelled = false;
    fetchStatusConsole(session, view)
      .then((data) => {
        if (!cancelled) setRows(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load console");
      });
    return () => {
      cancelled = true;
    };
  }, [session, view]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Status Console</h2>
      <div style={{ display: "flex", gap: "0.4rem", marginBottom: "1rem" }}>
        {(["private", "common"] as const).map((id) => (
          <button
            key={id}
            type="button"
            onClick={() => setView(id)}
            style={{
              ...buttonStyle,
              background: view === id ? "var(--color-primary)" : "var(--color-muted)",
              color: view === id ? "var(--color-on-primary)" : "var(--color-foreground)",
            }}
          >
            {id === "private" ? "Private" : "Common"}
          </button>
        ))}
      </div>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <div style={{ overflow: "auto", maxHeight: "60vh", border: "1px solid rgba(242,247,245,0.15)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
          <thead>
            <tr>
              {["Building", "Floor", "Location", "Stay", "Room", "Open CO"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, 100).map((row) => (
              <tr key={row.location_id}>
                <td style={tdStyle}>{row.building_name}</td>
                <td style={tdStyle}>{row.floor_name}</td>
                <td style={tdStyle}>{row.location_name}</td>
                <td style={tdStyle}>
                  {view === "private" ? (
                    <select
                      className="ho-select"
                      value={row.stay_status}
                      onChange={async (e) => {
                        setError(null);
                        try {
                          await setStayStatus(session, row.location_id, e.target.value);
                          await reload();
                        } catch (err) {
                          setError(err instanceof Error ? err.message : "Stay update failed");
                        }
                      }}
                    >
                      {["VACANT", "OCCUPIED", "ARRIVAL", "DEPARTURE"].map((code) => (
                        <option key={code} value={code}>
                          {code}
                        </option>
                      ))}
                    </select>
                  ) : (
                    row.stay_status
                  )}
                </td>
                <td style={tdStyle}>{row.room_status_code ?? "—"}</td>
                <td style={tdStyle}>{row.open_order_number ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > 100 ? <p style={{ opacity: 0.7 }}>Showing 100 of {rows.length}</p> : null}
    </section>
  );
}

export function RoomIndicator({ session }: { session: AuthSession }) {
  const [page, setPage] = useState(1);
  const [data, setData] = useState<RoomIndicatorPage | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchRoomIndicator(session, page)
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load indicator");
      });
    return () => {
      cancelled = true;
    };
  }, [session, page]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Room Indicator</h2>
      <p style={{ opacity: 0.8 }}>
        {data ? `Page ${data.page} of ${totalPages} · ${data.total} rooms` : "Loading…"}
      </p>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(7.5rem, 1fr))",
          gap: "0.55rem",
        }}
      >
        {data?.items.map((item) => (
          <div
            key={item.location_id}
            style={{
              border: "1px solid rgba(242,247,245,0.18)",
              padding: "0.65rem",
              background: "rgba(8,18,16,0.35)",
              minHeight: "4.5rem",
            }}
          >
            <div style={{ fontWeight: 600 }}>{item.location_name}</div>
            <div style={{ opacity: 0.75, fontSize: "0.85rem" }}>
              {item.building_name} · {item.floor_name}
            </div>
            <div style={{ marginTop: "0.35rem", fontSize: "0.9rem" }}>
              {item.room_status_code ?? "—"} · {item.stay_status}
            </div>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", gap: "0.5rem", marginTop: "1rem", alignItems: "center" }}>
        <button type="button" style={buttonStyle} disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
          Previous
        </button>
        <button
          type="button"
          style={buttonStyle}
          disabled={page >= totalPages}
          onClick={() => setPage((p) => p + 1)}
        >
          Next
        </button>
      </div>
    </section>
  );
}
