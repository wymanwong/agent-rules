import { FormEvent, useEffect, useState } from "react";
import { buttonStyle, inputStyle, panel, tdStyle, thStyle } from "./ui";
import type { AuthSession } from "./auth";
import {
  AssetRow,
  ConciergeOrder,
  InventoryRow,
  MaintenanceOrder,
  MapOverlay,
  MeterReading,
  PmOrder,
  completeMaintenanceOrder,
  createConcierge,
  createDutyLog,
  createIncident,
  createMaintenanceOrder,
  createMeterReading,
  fetchAssets,
  fetchConcierge,
  fetchInventory,
  fetchLocationTree,
  fetchLocations,
  fetchMaintenanceOrders,
  fetchMapOverlay,
  fetchMeters,
  fetchPmAll,
  fetchPmDue,
  loanInventory,
  startMaintenanceOrder,
} from "./api";

type FmTab = "pm" | "mo" | "inventory" | "assets" | "meters";

export function FmScreen({ session }: { session: AuthSession }) {
  const [tab, setTab] = useState<FmTab>("pm");
  const [pm, setPm] = useState<PmOrder[]>([]);
  const [mos, setMos] = useState<MaintenanceOrder[]>([]);
  const [inventory, setInventory] = useState<InventoryRow[]>([]);
  const [assets, setAssets] = useState<AssetRow[]>([]);
  const [meters, setMeters] = useState<MeterReading[]>([]);
  const [locationId, setLocationId] = useState("");
  const [moTitle, setMoTitle] = useState("AC not cooling");
  const [meterName, setMeterName] = useState("Main water");
  const [meterValue, setMeterValue] = useState("1050");
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    const [pmRows, moRows, invRows, assetRows, meterRows, locations] = await Promise.all([
      tab === "pm" ? fetchPmDue(session) : fetchPmAll(session),
      fetchMaintenanceOrders(session),
      fetchInventory(session),
      fetchAssets(session),
      fetchMeters(session),
      fetchLocations(session),
    ]);
    setPm(pmRows);
    setMos(moRows);
    setInventory(invRows);
    setAssets(assetRows);
    setMeters(meterRows);
    if (!locationId && locations[0]) setLocationId(locations[0].id);
  }

  useEffect(() => {
    let cancelled = false;
    reload()
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load FM");
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session, tab]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>FM / Engineering</h2>
      <div className="ho-toolbar">
        {(
          [
            ["pm", "PM due"],
            ["mo", "MO listing"],
            ["inventory", "Inventory"],
            ["assets", "Assets"],
            ["meters", "Meters"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={`ho-btn ho-btn-chip${tab === id ? " is-active" : ""}`}
            aria-pressed={tab === id}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}

      {tab === "pm" ? (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
          <thead>
            <tr>
              {["Asset", "Task", "Next due", "Due?"].map((h) => (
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
                <td style={tdStyle}>{row.due ? "Yes" : "No"}</td>
              </tr>
            ))}
            {pm.length === 0 ? (
              <tr>
                <td style={tdStyle} colSpan={4}>
                  No PM items
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      ) : null}

      {tab === "mo" ? (
        <>
          <form
            onSubmit={async (event: FormEvent) => {
              event.preventDefault();
              setError(null);
              try {
                await createMaintenanceOrder(session, { location_id: locationId, title: moTitle });
                await reload();
              } catch (err) {
                setError(err instanceof Error ? err.message : "Create MO failed");
              }
            }}
            className="ho-toolbar"
          >
            <input
              value={moTitle}
              onChange={(e) => setMoTitle(e.target.value)}
              style={{ ...inputStyle, minWidth: "14rem" }}
              placeholder="MO title"
            />
            <button type="submit" className="ho-btn ho-btn-primary">
              Create MO
            </button>
          </form>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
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
              {mos.map((row) => (
                <tr key={row.id}>
                  <td style={tdStyle}>{row.title}</td>
                  <td style={tdStyle}>{row.status}</td>
                  <td style={tdStyle}>{row.created_at.slice(0, 19)}</td>
                  <td style={tdStyle}>
                    {row.status === "OPEN" ? (
                      <button
                        type="button"
                        style={buttonStyle}
                        onClick={async () => {
                          setError(null);
                          try {
                            await startMaintenanceOrder(
                              session,
                              row.id,
                              `https://example.com/mo/${row.id}.jpg`,
                            );
                            await reload();
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Start failed");
                          }
                        }}
                      >
                        Start + photo
                      </button>
                    ) : null}
                    {row.status === "IN_PROGRESS" ? (
                      <button
                        type="button"
                        style={buttonStyle}
                        onClick={async () => {
                          setError(null);
                          try {
                            await completeMaintenanceOrder(session, row.id);
                            await reload();
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Complete failed");
                          }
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
        </>
      ) : null}

      {tab === "inventory" ? (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
          <thead>
            <tr>
              {["Item", "Qty", "On loan", "Available", ""].map((h) => (
                <th key={h || "a"} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {inventory.map((row) => (
              <tr key={row.id}>
                <td style={tdStyle}>{row.name}</td>
                <td style={tdStyle}>{row.quantity}</td>
                <td style={tdStyle}>{row.on_loan}</td>
                <td style={tdStyle}>{row.available}</td>
                <td style={tdStyle}>
                  <button
                    type="button"
                    style={buttonStyle}
                    disabled={row.available < 1}
                    onClick={async () => {
                      setError(null);
                      try {
                        await loanInventory(session, row.id, 1);
                        await reload();
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "Loan failed");
                      }
                    }}
                  >
                    Loan 1
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}

      {tab === "assets" ? (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
          <thead>
            <tr>
              {["Name", "Tag", "Location"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {assets.map((row) => (
              <tr key={row.id}>
                <td style={tdStyle}>{row.name}</td>
                <td style={tdStyle}>{row.tag}</td>
                <td style={tdStyle}>{row.location_id ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}

      {tab === "meters" ? (
        <>
          <form
            onSubmit={async (event: FormEvent) => {
              event.preventDefault();
              setError(null);
              try {
                await createMeterReading(session, {
                  meter_name: meterName,
                  reading: Number(meterValue),
                  unit: "m3",
                  location_id: locationId || undefined,
                });
                await reload();
              } catch (err) {
                setError(err instanceof Error ? err.message : "Meter save failed");
              }
            }}
            className="ho-toolbar"
          >
            <input
              value={meterName}
              onChange={(e) => setMeterName(e.target.value)}
              style={{ ...inputStyle, minWidth: "10rem" }}
            />
            <input
              value={meterValue}
              onChange={(e) => setMeterValue(e.target.value)}
              style={{ ...inputStyle, width: "8rem" }}
              inputMode="decimal"
            />
            <button type="submit" className="ho-btn ho-btn-primary">
              Record reading
            </button>
          </form>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
            <thead>
              <tr>
                {["Meter", "Reading", "Unit", "When"].map((h) => (
                  <th key={h} style={thStyle}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {meters.map((row) => (
                <tr key={row.id}>
                  <td style={tdStyle}>{row.meter_name}</td>
                  <td style={tdStyle}>{row.reading}</td>
                  <td style={tdStyle}>{row.unit}</td>
                  <td style={tdStyle}>{row.recorded_at.slice(0, 19)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : null}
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
      <form onSubmit={onCreate} className="ho-toolbar">
        <input value={guest} onChange={(e) => setGuest(e.target.value)} style={inputStyle} />
        <input
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          style={{ ...inputStyle, minWidth: "14rem" }}
        />
        <button type="submit" className="ho-btn ho-btn-primary">
          Create baggage
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0 }}>
        {orders.map((o) => (
          <li key={o.id} style={{ padding: "0.45rem 0", borderBottom: "1px solid var(--color-border)" }}>
            {o.order_number} · {o.kind} · {o.guest_name} · {o.description} · {o.status}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function MapScreen({ session }: { session: AuthSession }) {
  const [overlay, setOverlay] = useState<MapOverlay | null>(null);
  const [floorId, setFloorId] = useState("");
  const [floors, setFloors] = useState<Array<{ id: string; name: string }>>([]);
  const [duty, setDuty] = useState("Night handoff");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchLocationTree(session)
      .then((tree) => {
        if (cancelled) return;
        const flat = tree.buildings.flatMap((b) => b.floors.map((f) => ({ id: f.id, name: `${b.name} · ${f.name}` })));
        setFloors(flat);
        setFloorId(flat[0]?.id ?? "");
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load floors");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  useEffect(() => {
    if (!floorId) return;
    let cancelled = false;
    fetchMapOverlay(session, floorId)
      .then((data) => {
        if (!cancelled) setOverlay(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load map");
      });
    return () => {
      cancelled = true;
    };
  }, [session, floorId]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Floor map</h2>
      <div className="ho-toolbar">
        <select
          className="ho-select"
          value={floorId}
          onChange={(e) => setFloorId(e.target.value)}
          style={{ minWidth: "14rem" }}
        >
          {floors.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name}
            </option>
          ))}
        </select>
        <button
          type="button"
          style={buttonStyle}
          onClick={async () => {
            await createDutyLog(session, duty);
            setDuty("Logged");
          }}
        >
          Duty log
        </button>
        <button
          type="button"
          style={buttonStyle}
          onClick={async () => {
            await createIncident(session, "Guest slip reported");
          }}
        >
          Log incident
        </button>
      </div>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      {overlay ? (
        <>
          <p className="ho-muted">
            {overlay.building_name} · {overlay.floor_name} · rooms {overlay.counts.rooms} · open CO{" "}
            {overlay.counts.open_cleaning_orders} · jobs {overlay.counts.open_jobs} · MO{" "}
            {overlay.counts.open_maintenance_orders}
          </p>
          <svg viewBox="0 0 320 220" width="100%" style={{ maxWidth: 640, background: "var(--color-surface-deep)", borderRadius: 8 }}>
            {overlay.cells.map((cell) => (
              <g key={cell.location_id}>
                <rect x={cell.x} y={cell.y} width={28} height={22} rx={3} fill="#2563eb" opacity={0.85} />
                <text x={cell.x + 14} y={cell.y + 14} textAnchor="middle" fill="#ffffff" fontSize="8">
                  {cell.name.slice(-3)}
                </text>
              </g>
            ))}
          </svg>
        </>
      ) : null}
    </section>
  );
}
