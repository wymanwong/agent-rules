import { FormEvent, useEffect, useState, type CSSProperties } from "react";
import type { AuthSession } from "./auth";
import {
  DndMurRow,
  JobOrder,
  LostFound,
  PushMessage,
  createJob,
  createLostFound,
  fetchDndMur,
  fetchJobs,
  fetchLocations,
  fetchLostFound,
  fetchPushInbox,
  markJobPending,
  registerPushDevice,
  tickPush,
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

type DndFilter = "all" | "active" | "dnd_exceeded" | "mur_exceeded";

export function DndMurConsole({ session }: { session: AuthSession }) {
  const [filter, setFilter] = useState<DndFilter>("dnd_exceeded");
  const [rows, setRows] = useState<DndMurRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchDndMur(session, filter)
      .then((data) => {
        if (!cancelled) setRows(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load DND/MUR");
      });
    return () => {
      cancelled = true;
    };
  }, [session, filter]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>DND / MUR</h2>
      <div style={{ display: "flex", gap: "0.4rem", marginBottom: "1rem", flexWrap: "wrap" }}>
        {(
          [
            ["dnd_exceeded", "DND exceeded"],
            ["mur_exceeded", "MUR exceeded"],
            ["active", "Active"],
            ["all", "All rooms"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setFilter(id)}
            style={{
              ...buttonStyle,
              background: filter === id ? "#f2f7f5" : "transparent",
              color: filter === id ? "#10241f" : "#f2f7f5",
            }}
          >
            {label}
          </button>
        ))}
      </div>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <div style={{ overflow: "auto", maxHeight: "60vh", border: "1px solid rgba(242,247,245,0.15)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
          <thead>
            <tr>
              {["Building", "Floor", "Room", "DND min", "MUR min", "Flags"].map((h) => (
                <th key={h} style={thStyle}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.location_id}>
                <td style={tdStyle}>{row.building_name}</td>
                <td style={tdStyle}>{row.floor_name}</td>
                <td style={tdStyle}>{row.location_name}</td>
                <td style={tdStyle}>{row.dnd_minutes ?? "—"}</td>
                <td style={tdStyle}>{row.mur_minutes ?? "—"}</td>
                <td style={tdStyle}>
                  {[row.dnd_exceeded ? "DND+" : null, row.mur_exceeded ? "MUR+" : null]
                    .filter(Boolean)
                    .join(" ") || "—"}
                </td>
              </tr>
            ))}
            {rows.length === 0 ? (
              <tr>
                <td style={tdStyle} colSpan={6}>
                  No rooms match this filter
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function JobsAndPush({ session }: { session: AuthSession }) {
  const [jobs, setJobs] = useState<JobOrder[]>([]);
  const [inbox, setInbox] = useState<PushMessage[]>([]);
  const [title, setTitle] = useState("Guest request");
  const [locationId, setLocationId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function reload() {
    const [jobRows, pushRows] = await Promise.all([fetchJobs(session), fetchPushInbox(session)]);
    setJobs(jobRows);
    setInbox(pushRows);
  }

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      registerPushDevice(session, `web-${session.user.id}`),
      fetchLocations(session),
      fetchJobs(session),
      fetchPushInbox(session),
    ])
      .then(([, locations, jobRows, pushRows]) => {
        if (cancelled) return;
        setLocationId(locations[0]?.id ?? "");
        setJobs(jobRows);
        setInbox(pushRows);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load jobs");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await createJob(session, {
        location_id: locationId,
        title,
        courtesy_call: true,
        due_in_minutes: 60,
      });
      setMessage("Job created");
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Job Orders + Push</h2>
      <form onSubmit={onCreate} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          style={{
            padding: "0.5rem 0.7rem",
            border: "1px solid rgba(242,247,245,0.25)",
            background: "rgba(255,255,255,0.06)",
            color: "#f2f7f5",
            font: "inherit",
            minWidth: "14rem",
          }}
        />
        <button type="submit" style={buttonStyle}>
          Create job
        </button>
        <button
          type="button"
          style={buttonStyle}
          onClick={async () => {
            await tickPush(session);
            await reload();
          }}
        >
          Tick pending push
        </button>
      </form>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      {message ? <p style={{ color: "#b8f0c8" }}>{message}</p> : null}
      <div style={{ display: "grid", gridTemplateColumns: "1.2fr 1fr", gap: "1rem" }}>
        <div style={{ border: "1px solid rgba(242,247,245,0.15)", overflow: "auto", maxHeight: "50vh" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
            <thead>
              <tr>
                {["Job", "Room", "Status", ""].map((h) => (
                  <th key={h || "a"} style={thStyle}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.id}>
                  <td style={tdStyle}>
                    {job.order_number}
                    {job.courtesy_call ? " · call" : ""}
                  </td>
                  <td style={tdStyle}>{job.location_name}</td>
                  <td style={tdStyle}>{job.status}</td>
                  <td style={tdStyle}>
                    {job.status !== "PENDING" && job.status !== "COMPLETE" ? (
                      <button
                        type="button"
                        style={buttonStyle}
                        onClick={async () => {
                          await markJobPending(session, job.id);
                          await reload();
                        }}
                      >
                        Mark pending
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div style={{ border: "1px solid rgba(242,247,245,0.15)", padding: "0.75rem", maxHeight: "50vh", overflow: "auto" }}>
          <h3 style={{ marginTop: 0 }}>Push inbox</h3>
          {inbox.length === 0 ? <p style={{ opacity: 0.7 }}>No pushes yet</p> : null}
          {inbox
            .slice()
            .reverse()
            .map((msg) => (
              <div key={msg.id} style={{ marginBottom: "0.65rem" }}>
                <div style={{ fontWeight: 600 }}>{msg.title}</div>
                <div style={{ opacity: 0.75, fontSize: "0.85rem" }}>
                  {msg.kind} · {msg.body}
                </div>
              </div>
            ))}
        </div>
      </div>
    </section>
  );
}

export function LostFoundPanel({ session }: { session: AuthSession }) {
  const [items, setItems] = useState<LostFound[]>([]);
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchLostFound(session)
      .then((rows) => {
        if (!cancelled) setItems(rows);
      })
      .catch((err: unknown) => {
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
      const item = await createLostFound(session, { description });
      setItems((prev) => [item, ...prev]);
      setDescription("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>HK Lost & Found</h2>
      <form onSubmit={onCreate} style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
        <input
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          required
          placeholder="Item description"
          style={{
            flex: 1,
            padding: "0.5rem 0.7rem",
            border: "1px solid rgba(242,247,245,0.25)",
            background: "rgba(255,255,255,0.06)",
            color: "#f2f7f5",
            font: "inherit",
          }}
        />
        <button type="submit" style={buttonStyle}>
          Log item
        </button>
      </form>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
        {items.map((item) => (
          <li
            key={item.id}
            style={{
              borderBottom: "1px solid rgba(242,247,245,0.1)",
              padding: "0.55rem 0",
            }}
          >
            {item.description} · {item.status}
          </li>
        ))}
      </ul>
    </section>
  );
}
