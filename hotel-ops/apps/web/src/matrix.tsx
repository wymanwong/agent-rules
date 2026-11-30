import { useEffect, useState, type CSSProperties } from "react";
import type { AuthSession } from "./auth";
import {
  DashboardWidgets,
  MatrixPattern,
  Tasksheet,
  fetchDashboardWidgets,
  fetchMatrixPatterns,
  fetchTasksheets,
  runMatrix,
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
  position: "sticky",
  top: 0,
  background: "#16332d",
};
const tdStyle: CSSProperties = {
  padding: "0.5rem 0.65rem",
  borderBottom: "1px solid rgba(242,247,245,0.08)",
};

export function MatrixScreen({ session }: { session: AuthSession }) {
  const [patterns, setPatterns] = useState<MatrixPattern[]>([]);
  const [sheets, setSheets] = useState<Tasksheet[]>([]);
  const [widgets, setWidgets] = useState<DashboardWidgets | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  async function reload() {
    const [p, t, w] = await Promise.all([
      fetchMatrixPatterns(session),
      fetchTasksheets(session),
      fetchDashboardWidgets(session),
    ]);
    setPatterns(p);
    setSheets(t);
    setWidgets(w);
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load matrix");
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onRun() {
    setBusy(true);
    setError(null);
    setNote(null);
    try {
      const result = await runMatrix(session);
      setSheets(result);
      setNote(`Assigned ${result.reduce((n, s) => n + s.location_count, 0)} rooms`);
      setWidgets(await fetchDashboardWidgets(session));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Matrix run failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Matrix</h2>
      <p style={{ opacity: 0.8 }}>Floor patterns → attendant tasksheets for today</p>
      {widgets ? (
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", marginBottom: "1rem", opacity: 0.9 }}>
          <span>Open COs {widgets.open_cleaning_orders}</span>
          <span>DND+ {widgets.dnd_exceeded_rooms}</span>
          <span>Pending jobs {widgets.pending_jobs}</span>
          <span>Sheets {widgets.tasksheet_count}</span>
          <span>Assigned rooms {widgets.assigned_rooms_today}</span>
        </div>
      ) : null}
      <button type="button" style={buttonStyle} disabled={busy} onClick={onRun}>
        {busy ? "Running…" : "Run matrix for today"}
      </button>
      {note ? <p style={{ color: "#b8f0c8" }}>{note}</p> : null}
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}

      <h3>Patterns (Tower A → attendant)</h3>
      <div style={{ overflow: "auto", maxHeight: "28vh", border: "1px solid rgba(242,247,245,0.15)", marginBottom: "1rem" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
          <thead>
            <tr>
              {["Building", "Floor", "Attendant"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {patterns.slice(0, 30).map((p) => (
              <tr key={p.floor_id}>
                <td style={tdStyle}>{p.building_name}</td>
                <td style={tdStyle}>{p.floor_name}</td>
                <td style={tdStyle}>{p.attendant_name}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>Tasksheets</h3>
      <div style={{ overflow: "auto", maxHeight: "32vh", border: "1px solid rgba(242,247,245,0.15)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
          <thead>
            <tr>
              {["Attendant", "Rooms", "Orders", "Sample rooms"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sheets.map((s) => (
              <tr key={s.attendant_id}>
                <td style={tdStyle}>{s.attendant_name}</td>
                <td style={tdStyle}>{s.location_count}</td>
                <td style={tdStyle}>{s.order_count}</td>
                <td style={tdStyle}>{s.location_names.slice(0, 8).join(", ")}</td>
              </tr>
            ))}
            {sheets.length === 0 ? (
              <tr>
                <td style={tdStyle} colSpan={4}>
                  No tasksheets yet — run matrix
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </section>
  );
}
