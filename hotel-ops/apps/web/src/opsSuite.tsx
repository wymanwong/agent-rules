import { FormEvent, useEffect, useState } from "react";
import type { AuthSession } from "./auth";
import {
  CleaningDashboard,
  DashboardWidgets,
  closeIncident,
  createIncident,
  investigateIncident,
  createDutyLog,
  fetchCleaningDashboard,
  fetchCleaningOrders,
  fetchDashboardWidgets,
  fetchDutyLogs,
  fetchIncidents,
} from "./api";
import { buttonStyle, inputStyle, panel, tdStyle, thStyle } from "./ui";
import {
  completeServiceOrder,
  createServiceOrder,
  fetchChecklist,
  fetchServiceOrders,
  updateChecklistItem,
  type ChecklistItem,
  type ServiceOrder,
} from "./servicesApi";

export function HomeDashboard({
  session,
  propertyName,
  onNavigate,
}: {
  session: AuthSession;
  propertyName: string;
  onNavigate: (view: string) => void;
}) {
  const [widgets, setWidgets] = useState<DashboardWidgets | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchDashboardWidgets(session)
      .then((w) => {
        if (!cancelled) setWidgets(w);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load dashboard");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  const cards: Array<{ label: string; value: number | string; view?: string }> = widgets
    ? [
        { label: "Open COs", value: widgets.open_cleaning_orders, view: "orders" },
        { label: "DND exceeded", value: widgets.dnd_exceeded_rooms, view: "dnd-mur" },
        { label: "Pending jobs", value: widgets.pending_jobs, view: "jobs" },
        { label: "Tasksheets", value: widgets.tasksheet_count, view: "matrix" },
        { label: "Rooms assigned", value: widgets.assigned_rooms_today, view: "matrix" },
        { label: "Open MOs", value: widgets.open_maintenance_orders ?? 0, view: "fm" },
        { label: "Guest services", value: widgets.open_service_orders ?? 0, view: "guest" },
        { label: "Incidents", value: widgets.open_incidents ?? 0, view: "incidents" },
      ]
    : [];

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>{propertyName || "Dashboard"}</h2>
      <p className="ho-muted">Cleaning loop pulse — tap a card to jump</p>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))",
          gap: "0.75rem",
          marginTop: "1rem",
        }}
      >
        {cards.map((card) => (
          <button
            key={card.label}
            type="button"
            onClick={() => card.view && onNavigate(card.view)}
            style={{
              textAlign: "left",
              border: "1px solid var(--color-border)",
              borderRadius: 12,
              padding: "0.9rem 1rem",
              background: "var(--color-muted)",
              cursor: card.view ? "pointer" : "default",
              font: "inherit",
              minHeight: 88,
            }}
          >
            <div style={{ fontSize: "0.8rem", color: "var(--color-muted-foreground)" }}>{card.label}</div>
            <div style={{ fontFamily: "var(--font-heading)", fontSize: "1.75rem", marginTop: 4 }}>
              {card.value}
            </div>
          </button>
        ))}
      </div>
    </section>
  );
}

export function DutyScreen({ session }: { session: AuthSession }) {
  const [rows, setRows] = useState<Array<{ id: string; body: string; created_at: string; author_id: string; author_name?: string }>>([]);
  const [body, setBody] = useState("Shift handoff notes");
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    setRows(await fetchDutyLogs(session));
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load duty log");
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Duty log</h2>
      <form
        className="ho-toolbar"
        onSubmit={async (e: FormEvent) => {
          e.preventDefault();
          setError(null);
          try {
            await createDutyLog(session, body);
            await reload();
          } catch (err) {
            setError(err instanceof Error ? err.message : "Save failed");
          }
        }}
      >
        <input value={body} onChange={(e) => setBody(e.target.value)} style={{ ...inputStyle, minWidth: "18rem" }} />
        <button type="submit" className="ho-btn ho-btn-primary">
          Add entry
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0 }}>
        {rows.map((row) => (
          <li key={row.id} style={{ padding: "0.5rem 0", borderBottom: "1px solid var(--color-border)" }}>
            {row.created_at.slice(0, 19)} · {row.author_name || row.author_id} · {row.body}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function IncidentsScreen({ session }: { session: AuthSession }) {
  const [rows, setRows] = useState<Array<{ id: string; title: string; status: string; notes: string; created_at: string }>>(
    [],
  );
  const [title, setTitle] = useState("Guest incident");
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    setRows(await fetchIncidents(session));
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load incidents");
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Incident reports</h2>
      <form
        className="ho-toolbar"
        onSubmit={async (e: FormEvent) => {
          e.preventDefault();
          setError(null);
          try {
            await createIncident(session, title);
            await reload();
          } catch (err) {
            setError(err instanceof Error ? err.message : "Create failed");
          }
        }}
      >
        <input value={title} onChange={(e) => setTitle(e.target.value)} style={{ ...inputStyle, minWidth: "16rem" }} />
        <button type="submit" className="ho-btn ho-btn-primary">
          Log incident
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            {["Title", "Status", "Created", ""].map((h) => (
              <th key={h || "a"} style={thStyle}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td style={tdStyle}>{row.title}</td>
              <td style={tdStyle}>{row.status}</td>
              <td style={tdStyle}>{row.created_at.slice(0, 19)}</td>
              <td style={tdStyle}>
                <span style={{ display: "flex", gap: "0.3rem" }}>
                  {row.status === "OPEN" ? (
                    <button
                      type="button"
                      style={buttonStyle}
                      onClick={async () => {
                        await investigateIncident(session, row.id);
                        await reload();
                      }}
                    >
                      Investigate
                    </button>
                  ) : null}
                  {row.status !== "CLOSED" ? (
                    <button
                      type="button"
                      style={buttonStyle}
                      onClick={async () => {
                        await closeIncident(session, row.id);
                        await reload();
                      }}
                    >
                      Close
                    </button>
                  ) : null}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export function CleaningDashboardScreen({ session }: { session: AuthSession }) {
  const [data, setData] = useState<CleaningDashboard | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchCleaningDashboard(session)
      .then((payload) => {
        if (!cancelled) setData(payload);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load cleaning dashboard");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Cleaning dashboard</h2>
      <p className="ho-muted">Today’s CO pulse by status</p>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      {data ? (
        <>
          <div className="ho-toolbar" style={{ marginTop: "0.75rem" }}>
            <span>Open {data.open_total}</span>
            <span>Completed {data.completed}</span>
            <span>DND exceeded {data.dnd_active}</span>
            <span>{data.work_date}</span>
          </div>
          <table style={{ width: "100%", borderCollapse: "collapse", marginTop: "0.75rem" }}>
            <thead>
              <tr>
                {["Status", "Count"].map((h) => (
                  <th key={h} style={thStyle}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.by_status).map(([status, count]) => (
                <tr key={status}>
                  <td style={tdStyle}>{status}</td>
                  <td style={tdStyle}>{count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : null}
    </section>
  );
}

export function GuestServicesScreen({
  session,
  kind,
  title,
}: {
  session: AuthSession;
  kind: "guest" | "posting" | "minibar" | "other" | "facility";
  title: string;
}) {
  const [rows, setRows] = useState<ServiceOrder[]>([]);
  const [orderTitle, setOrderTitle] = useState("");
  const [guest, setGuest] = useState("Guest");
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    setRows(await fetchServiceOrders(session, kind));
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
    });
    return () => {
      cancelled = true;
    };
  }, [session, kind]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>{title}</h2>
      <form
        className="ho-toolbar"
        onSubmit={async (e: FormEvent) => {
          e.preventDefault();
          setError(null);
          try {
            await createServiceOrder(session, {
              kind,
              title: orderTitle || `${title} request`,
              guest_name: guest,
            });
            setOrderTitle("");
            await reload();
          } catch (err) {
            setError(err instanceof Error ? err.message : "Create failed");
          }
        }}
      >
        <input
          value={orderTitle}
          onChange={(e) => setOrderTitle(e.target.value)}
          placeholder="Title"
          style={{ ...inputStyle, minWidth: "12rem" }}
        />
        <input value={guest} onChange={(e) => setGuest(e.target.value)} style={inputStyle} />
        <button type="submit" className="ho-btn ho-btn-primary">
          Create
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            {["Title", "Guest", "Status", ""].map((h) => (
              <th key={h || "a"} style={thStyle}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td style={tdStyle}>{row.title}</td>
              <td style={tdStyle}>{row.guest_name}</td>
              <td style={tdStyle}>{row.status}</td>
              <td style={tdStyle}>
                {row.status !== "COMPLETE" ? (
                  <button
                    type="button"
                    style={buttonStyle}
                    onClick={async () => {
                      await completeServiceOrder(session, row.id);
                      await reload();
                    }}
                  >
                    Complete
                  </button>
                ) : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export function InspectionChecklistScreen({ session }: { session: AuthSession }) {
  const [orderId, setOrderId] = useState("");
  const [orders, setOrders] = useState<Array<{ id: string; order_number: string }>>([]);
  const [items, setItems] = useState<ChecklistItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchCleaningOrders(session, "open")
      .then((rows) => {
        if (cancelled) return;
        setOrders(rows.map((r) => ({ id: r.id, order_number: r.order_number })));
        setOrderId(rows[0]?.id ?? "");
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load orders");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  useEffect(() => {
    if (!orderId) {
      setItems([]);
      return;
    }
    let cancelled = false;
    fetchChecklist(session, orderId)
      .then((data) => {
        if (!cancelled) setItems(data.items);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load checklist");
      });
    return () => {
      cancelled = true;
    };
  }, [session, orderId]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Inspection checklist</h2>
      <p className="ho-muted">Default 10-item room checklist (pass/fail)</p>
      <select className="ho-select" value={orderId} onChange={(e) => setOrderId(e.target.value)} style={{ maxWidth: 320 }}>
        {orders.map((o) => (
          <option key={o.id} value={o.id}>
            {o.order_number}
          </option>
        ))}
      </select>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0, marginTop: "1rem" }}>
        {items.map((item) => (
          <li
            key={item.id}
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "0.75rem",
              padding: "0.55rem 0",
              borderBottom: "1px solid var(--color-border)",
            }}
          >
            <span>{item.label}</span>
            <span style={{ display: "flex", gap: "0.35rem" }}>
              <button
                type="button"
                className={`ho-btn ho-btn-chip${item.passed === true ? " is-active" : ""}`}
                onClick={async () => {
                  const next = await updateChecklistItem(session, orderId, item.id, true);
                  setItems(next.items);
                }}
              >
                Pass
              </button>
              <button
                type="button"
                className={`ho-btn ho-btn-chip${item.passed === false ? " is-active" : ""}`}
                onClick={async () => {
                  const next = await updateChecklistItem(session, orderId, item.id, false);
                  setItems(next.items);
                }}
              >
                Fail
              </button>
            </span>
          </li>
        ))}
        {items.length === 0 ? <li className="ho-muted">No open cleaning orders for checklist</li> : null}
      </ul>
    </section>
  );
}
