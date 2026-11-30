import { FormEvent, useEffect, useState } from "react";
import { buttonStyle, panel, tdStyle, thStyle } from "./ui";
import type { AuthSession } from "./auth";
import {
  DndMurRow,
  JobOrder,
  LostFound,
  PushMessage,
  claimLostFound,
  closeLostFound,
  completeJob,
  createJob,
  markPushRead,
  reassignJob,
  createLostFound,
  fetchDndMur,
  fetchJobs,
  fetchLocations,
  fetchLostFound,
  fetchPushInbox,
  fetchStaff,
  markJobPending,
  registerPushDevice,
  startJob,
  tickPush,
} from "./api";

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
              background: filter === id ? "var(--color-primary)" : "var(--color-muted)",
              color: filter === id ? "var(--color-on-primary)" : "var(--color-foreground)",
            }}
          >
            {label}
          </button>
        ))}
      </div>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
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
  const [staff, setStaff] = useState<Array<{ id: string; display_name: string }>>([]);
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
      fetchStaff(session),
    ])
      .then(([, locations, jobRows, pushRows, people]) => {
        if (cancelled) return;
        setLocationId(locations[0]?.id ?? "");
        setJobs(jobRows);
        setInbox(pushRows);
        setStaff(people);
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
            background: "var(--color-card)",
            color: "var(--color-foreground)",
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
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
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
                    <span style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap" }}>
                      {job.status !== "PENDING" && job.status !== "COMPLETE" && job.status !== "IN_PROGRESS" ? (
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
                      {job.status === "OPEN" || job.status === "PENDING" ? (
                        <button
                          type="button"
                          style={buttonStyle}
                          onClick={async () => {
                            await startJob(session, job.id);
                            await reload();
                          }}
                        >
                          Start
                        </button>
                      ) : null}
                      {job.status !== "COMPLETE" ? (
                        <select
                          className="ho-select"
                          value={job.assigned_to ?? ""}
                          onChange={async (e) => {
                            if (!e.target.value) return;
                            await reassignJob(session, job.id, e.target.value);
                            await reload();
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
                      {job.status !== "COMPLETE" ? (
                        <button
                          type="button"
                          style={buttonStyle}
                          onClick={async () => {
                            await completeJob(session, job.id);
                            await reload();
                          }}
                        >
                          Complete
                        </button>
                      ) : null}
                    </span>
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
                  {msg.delivery_status ? ` · ${msg.delivery_status}` : ""}
                  {msg.read ? " · read" : ""}
                </div>
                {!msg.read ? (
                  <button
                    type="button"
                    style={buttonStyle}
                    onClick={async () => {
                      await markPushRead(session, msg.id);
                      await reload();
                    }}
                  >
                    Mark read
                  </button>
                ) : null}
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
            background: "var(--color-card)",
            color: "var(--color-foreground)",
            font: "inherit",
          }}
        />
        <button type="submit" style={buttonStyle}>
          Log item
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
        {items.map((item) => (
          <li
            key={item.id}
            style={{
              borderBottom: "1px solid var(--color-border)",
              padding: "0.55rem 0",
              display: "flex",
              justifyContent: "space-between",
              gap: "0.75rem",
              alignItems: "center",
            }}
          >
            <span>
              {item.description} · {item.status}
            </span>
            <span style={{ display: "flex", gap: "0.3rem" }}>
              {item.status === "OPEN" ? (
                <button
                  type="button"
                  style={buttonStyle}
                  onClick={async () => {
                    const next = await claimLostFound(session, item.id);
                    setItems((prev) => prev.map((row) => (row.id === next.id ? next : row)));
                  }}
                >
                  Claim
                </button>
              ) : null}
              {item.status !== "CLOSED" ? (
                <button
                  type="button"
                  style={buttonStyle}
                  onClick={async () => {
                    const next = await closeLostFound(session, item.id);
                    setItems((prev) => prev.map((row) => (row.id === next.id ? next : row)));
                  }}
                >
                  Close
                </button>
              ) : null}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function CourtesyCallScreen({ session }: { session: AuthSession }) {
  const [jobs, setJobs] = useState<JobOrder[]>([]);
  const [title, setTitle] = useState("Courtesy call — amenities");
  const [locationId, setLocationId] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    const rows = await fetchJobs(session);
    setJobs(rows.filter((j) => j.courtesy_call));
  }

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchLocations(session), fetchJobs(session)])
      .then(([locations, jobRows]) => {
        if (cancelled) return;
        setLocationId(locations[0]?.id ?? "");
        setJobs(jobRows.filter((j) => j.courtesy_call));
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Courtesy Call</h2>
      <p className="ho-muted">Guest courtesy jobs with call flag and due window</p>
      <form
        className="ho-toolbar"
        onSubmit={async (event: FormEvent) => {
          event.preventDefault();
          setError(null);
          try {
            await createJob(session, {
              location_id: locationId,
              title,
              courtesy_call: true,
              due_in_minutes: 45,
            });
            await reload();
          } catch (err) {
            setError(err instanceof Error ? err.message : "Create failed");
          }
        }}
      >
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          style={{ ...buttonStyle, background: "var(--color-card)", minWidth: "16rem" }}
        />
        <button type="submit" className="ho-btn ho-btn-primary">
          Schedule call
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.92rem" }}>
        <thead>
          <tr>
            {["Job", "Room", "Status"].map((h) => (
              <th key={h} style={thStyle}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {jobs.map((job) => (
            <tr key={job.id}>
              <td style={tdStyle}>{job.order_number} · {job.title}</td>
              <td style={tdStyle}>{job.location_name}</td>
              <td style={tdStyle}>{job.status}</td>
            </tr>
          ))}
          {jobs.length === 0 ? (
            <tr>
              <td style={tdStyle} colSpan={3}>
                No courtesy calls yet
              </td>
            </tr>
          ) : null}
        </tbody>
      </table>
    </section>
  );
}
