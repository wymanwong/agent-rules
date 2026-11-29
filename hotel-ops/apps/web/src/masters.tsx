import { useEffect, useState, type CSSProperties } from "react";
import type { AuthSession } from "./auth";
import {
  LocationRow,
  LocationTree,
  RoomStatusRow,
  fetchLocationTree,
  fetchLocations,
  fetchRoomStatuses,
  setRoomStatusActive,
} from "./api";

const panel: CSSProperties = {
  padding: "1.25rem",
  maxWidth: 1100,
  margin: "0 auto",
};

export function LocationMaster({ session }: { session: AuthSession }) {
  const [rows, setRows] = useState<LocationRow[]>([]);
  const [tree, setTree] = useState<LocationTree | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchLocations(session), fetchLocationTree(session)])
      .then(([locations, locationTree]) => {
        if (!cancelled) {
          setRows(locations);
          setTree(locationTree);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load locations");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Location Master</h2>
      <p style={{ opacity: 0.8 }}>
        {tree
          ? `${tree.location_count} locations · ${tree.buildings.length} buildings`
          : "Loading…"}
      </p>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <div style={{ overflow: "auto", maxHeight: "60vh", border: "1px solid rgba(242,247,245,0.15)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
          <thead>
            <tr>
              {["Building", "Floor", "Location", "Category", "Kind"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, 80).map((row) => (
              <tr key={row.id}>
                <td style={tdStyle}>{row.building_name}</td>
                <td style={tdStyle}>{row.floor_name}</td>
                <td style={tdStyle}>{row.name}</td>
                <td style={tdStyle}>{row.category}</td>
                <td style={tdStyle}>{row.kind}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > 80 ? (
        <p style={{ opacity: 0.7 }}>Showing 80 of {rows.length}</p>
      ) : null}
    </section>
  );
}

export function RoomStatusMaster({ session }: { session: AuthSession }) {
  const [rows, setRows] = useState<RoomStatusRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyCode, setBusyCode] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchRoomStatuses(session)
      .then((statuses) => {
        if (!cancelled) setRows(statuses);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load statuses");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function toggle(code: string, active: boolean) {
    setBusyCode(code);
    setError(null);
    try {
      const updated = await setRoomStatusActive(session, code, active);
      setRows((prev) => prev.map((row) => (row.code === code ? updated : row)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    } finally {
      setBusyCode(null);
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Room Status Master</h2>
      <p style={{ opacity: 0.8 }}>Nine codes per property. Inactive codes drop out of later selectors.</p>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            {["Code", "Name", "Active"].map((h) => (
              <th key={h} style={thStyle}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.code}>
              <td style={tdStyle}>{row.code}</td>
              <td style={tdStyle}>{row.name}</td>
              <td style={tdStyle}>
                <button
                  type="button"
                  disabled={busyCode === row.code}
                  onClick={() => toggle(row.code, !row.active)}
                  style={{
                    padding: "0.35rem 0.7rem",
                    border: "1px solid rgba(242,247,245,0.35)",
                    background: row.active ? "#f2f7f5" : "transparent",
                    color: row.active ? "#10241f" : "#f2f7f5",
                    cursor: "pointer",
                    font: "inherit",
                  }}
                >
                  {row.active ? "Active" : "Inactive"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

const thStyle: CSSProperties = {
  textAlign: "left",
  padding: "0.55rem 0.65rem",
  borderBottom: "1px solid rgba(242,247,245,0.2)",
  position: "sticky",
  top: 0,
  background: "#12332d",
};

const tdStyle: CSSProperties = {
  padding: "0.45rem 0.65rem",
  borderBottom: "1px solid rgba(242,247,245,0.08)",
};
