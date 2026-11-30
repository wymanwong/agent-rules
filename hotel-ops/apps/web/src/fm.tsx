import { FormEvent, useEffect, useState, type CSSProperties } from "react";
import type { AuthSession } from "./auth";
import {
  ConciergeOrder,
  MapOverlay,
  PmOrder,
  createConcierge,
  createDutyLog,
  createIncident,
  fetchConcierge,
  fetchLocationTree,
  fetchMapOverlay,
  fetchPmDue,
} from "./api";

const panel: CSSProperties = { padding: "1.25rem", maxWidth: 1100, margin: "0 auto" };
const buttonStyle: CSSProperties = {
  padding: "0.45rem 0.75rem",
  border: "1px solid rgba(242, 247, 245, 0.35)",
  background: "#f2f7f5",
  color: "#10241f",
  font: "inherit",
  cursor: "pointer",
};
const thStyle: CSSProperties = {
  textAlign: "left",
  padding: "0.55rem 0.65rem",
  borderBottom: "1px solid rgba(242,247,245,0.2)",
  background: "#16332d",
};
const tdStyle: CSSProperties = {
  padding: "0.5rem 0.65rem",
  borderBottom: "1px solid rgba(242,247,245,0.08)",
};
const inputStyle: CSSProperties = {
  padding: "0.5rem 0.7rem",
  border: "1px solid rgba(242,247,245,0.25)",
  background: "rgba(255,255,255,0.06)",
  color: "#f2f7f5",
  font: "inherit",
};

export function FmScreen({ session }: { session: AuthSession }) {
  const [pm, setPm] = useState<PmOrder[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchPmDue(session)
      .then((rows) => {
        if (!cancelled) setPm(rows);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load PM");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>FM / Engineering</h2>
      <p style={{ opacity: 0.8 }}>PM calendar — due items</p>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
        <thead>
          <tr>
            {["Asset", "Task", "Next due"].map((h) => (
              <th key={h} style={thStyle}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {pm.map((row) => (
            <tr key={row.id}>
              <td style={tdStyle}>{row.asset_name}</td>
              <td style={tdStyle}>{row.title}</td>
              <td style={tdStyle}>{row.next_due}</td>
            </tr>
          ))}
          {pm.length === 0 ? (
            <tr>
              <td style={tdStyle} colSpan={3}>
                No due PM items
              </td>
            </tr>
          ) : null}
        </tbody>
      </table>
    </section>
  );
}

export function ConciergeScreen({ session }: { session: AuthSession }) {
  const [orders, setOrders] = useState<ConciergeOrder[]>([]);
  const [guest, setGuest] = useState("Lee");
  const [description, setDescription] = useState("2 suitcases");
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    setOrders(await fetchConcierge(session));
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      await createConcierge(session, {
        kind: "baggage",
        guest_name: guest,
        description,
      });
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Concierge</h2>
      <form onSubmit={onCreate} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <input value={guest} onChange={(e) => setGuest(e.target.value)} style={inputStyle} placeholder="Guest" />
        <input
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          style={{ ...inputStyle, minWidth: "14rem" }}
          placeholder="Description"
        />
        <button type="submit" style={buttonStyle}>
          Create baggage
        </button>
      </form>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0 }}>
        {orders.map((o) => (
          <li key={o.id} style={{ padding: "0.45rem 0", borderBottom: "1px solid rgba(242,247,245,0.1)" }}>
            {o.order_number} · {o.kind} · {o.guest_name} — {o.description} ({o.status})
          </li>
        ))}
      </ul>
    </section>
  );
}

export function MapScreen({ session }: { session: AuthSession }) {
  const [overlay, setOverlay] = useState<MapOverlay | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dutyNote, setDutyNote] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchLocationTree(session)
      .then(async (tree) => {
        const floorId = tree.buildings[0]?.floors[0]?.id;
        if (!floorId) return;
        const map = await fetchMapOverlay(session, floorId);
        if (!cancelled) setOverlay(map);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load map");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onDuty() {
    setDutyNote(null);
    await createDutyLog(session, "Floor walk complete");
    const incident = await createIncident(session, "Lobby wet floor");
    setDutyNote(`Duty logged · incident ${incident.id}`);
  }

  const width = overlay ? Math.max(400, ...overlay.cells.map((c) => c.x + 40)) : 400;
  const height = overlay ? Math.max(200, ...overlay.cells.map((c) => c.y + 40)) : 200;

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Floor map</h2>
      {overlay ? (
        <p style={{ opacity: 0.85 }}>
          {overlay.building_name} · {overlay.floor_name} — CO {overlay.counts.open_cleaning_orders} · Jobs{" "}
          {overlay.counts.open_jobs} · MO {overlay.counts.open_maintenance_orders}
        </p>
      ) : null}
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <button type="button" style={buttonStyle} onClick={onDuty}>
        Duty log + incident
      </button>
      {dutyNote ? <p style={{ color: "#b8f0c8" }}>{dutyNote}</p> : null}
      {overlay ? (
        <svg
          width="100%"
          viewBox={`0 0 ${width} ${height}`}
          style={{ marginTop: "1rem", background: "rgba(8,18,16,0.45)", border: "1px solid rgba(242,247,245,0.15)" }}
        >
          {overlay.cells.map((cell) => (
            <g key={cell.location_id}>
              <rect x={cell.x} y={cell.y} width={30} height={22} fill="#245b4e" stroke="rgba(242,247,245,0.35)" />
              <text x={cell.x + 15} y={cell.y + 15} textAnchor="middle" fill="#f2f7f5" fontSize="9">
                {cell.name.slice(-2)}
              </text>
            </g>
          ))}
        </svg>
      ) : null}
    </section>
  );
}
