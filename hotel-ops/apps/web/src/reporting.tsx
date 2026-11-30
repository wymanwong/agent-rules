import { FormEvent, useEffect, useRef, useState, type CSSProperties } from "react";
import type { AuthSession } from "./auth";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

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
  padding: "0.5rem 0.6rem",
  borderBottom: "1px solid rgba(242,247,245,0.2)",
  background: "#16332d",
};
const tdStyle: CSSProperties = {
  padding: "0.45rem 0.6rem",
  borderBottom: "1px solid rgba(242,247,245,0.08)",
  fontSize: "0.88rem",
};

type ReportMeta = { id: string; name: string };
type ReportPayload = { columns: string[]; rows: string[][]; work_date: string };
type ChatMsg = { id: string; display_name: string; body: string; created_at: string };
type ArchiveItem = { kind: string; id: string; label: string; status: string; created_at: string };

async function authed(session: AuthSession, path: string, init?: RequestInit) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.token}`,
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response;
}

export function ReportsScreen({ session }: { session: AuthSession }) {
  const [catalog, setCatalog] = useState<ReportMeta[]>([]);
  const [reportId, setReportId] = useState("room_status");
  const [payload, setPayload] = useState<ReportPayload | null>(null);
  const [saved, setSaved] = useState<Array<{ id: string; name: string; report_id: string }>>([]);
  const [embedUrl, setEmbedUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      authed(session, "/api/reports").then((r) => r.json()),
      authed(session, "/api/reports/saved").then((r) => r.json()),
      authed(session, "/api/metabase/embed").then((r) => r.json()),
    ])
      .then(([cats, mine, embed]) => {
        if (cancelled) return;
        setCatalog(cats);
        setSaved(mine);
        setEmbedUrl(embed.embed_url);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load reports");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function loadReport(id: string) {
    setReportId(id);
    setError(null);
    const data = await authed(session, `/api/reports/${id}`).then((r) => r.json());
    setPayload(data);
  }

  async function saveCurrent() {
    const name = `Saved ${reportId}`;
    await authed(session, "/api/reports/saved", {
      method: "POST",
      body: JSON.stringify({ name, report_id: reportId }),
    });
    const mine = await authed(session, "/api/reports/saved").then((r) => r.json());
    setSaved(mine);
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Reports</h2>
      <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap", marginBottom: "0.75rem" }}>
        {catalog.map((r) => (
          <button key={r.id} type="button" style={buttonStyle} onClick={() => loadReport(r.id)}>
            {r.name}
          </button>
        ))}
        <button type="button" style={buttonStyle} onClick={saveCurrent}>
          Save to My Reports
        </button>
        <a
          href={`${API_BASE}/api/reports/${reportId}/export?fmt=pdf`}
          style={{ ...buttonStyle, textDecoration: "none", display: "inline-block" }}
          onClick={async (e) => {
            e.preventDefault();
            const res = await authed(session, `/api/reports/${reportId}/export?fmt=pdf`);
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            window.open(url, "_blank");
          }}
        >
          Export PDF
        </a>
        <a
          href={`${API_BASE}/api/reports/${reportId}/export?fmt=csv`}
          style={{ ...buttonStyle, textDecoration: "none", display: "inline-block" }}
          onClick={async (e) => {
            e.preventDefault();
            const res = await authed(session, `/api/reports/${reportId}/export?fmt=csv`);
            const text = await res.text();
            const blob = new Blob([text], { type: "text/csv" });
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `${reportId}.csv`;
            a.click();
          }}
        >
          Export CSV
        </a>
      </div>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      {saved.length ? (
        <p style={{ opacity: 0.8 }}>My Reports: {saved.map((s) => s.name).join(" · ")}</p>
      ) : null}
      {embedUrl ? (
        <p style={{ opacity: 0.75, fontSize: "0.9rem" }}>
          Metabase embed (stub): <code style={{ wordBreak: "break-all" }}>{embedUrl}</code>
        </p>
      ) : null}
      {payload ? (
        <div style={{ overflow: "auto", maxHeight: "55vh", border: "1px solid rgba(242,247,245,0.15)" }}>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                {payload.columns.map((c) => (
                  <th key={c} style={thStyle}>
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {payload.rows.slice(0, 100).map((row, i) => (
                <tr key={i}>
                  {row.map((cell, j) => (
                    <td key={j} style={tdStyle}>
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p style={{ opacity: 0.7 }}>Pick a report to preview</p>
      )}
    </section>
  );
}

export function MessengerScreen({ session }: { session: AuthSession }) {
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [body, setBody] = useState("");
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;
    authed(session, "/api/messenger/history")
      .then((r) => r.json())
      .then((rows) => {
        if (!cancelled) setMessages(rows);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load chat");
      });

    const wsBase = API_BASE.replace(/^http/, "ws");
    const ws = new WebSocket(
      `${wsBase}/ws/messenger?token=${encodeURIComponent(session.token)}&property_id=${encodeURIComponent(session.property_id)}`,
    );
    wsRef.current = ws;
    ws.onopen = () => {
      if (!cancelled) setError(null);
    };
    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data) as ChatMsg;
      setMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]));
    };
    ws.onerror = () => {
      if (!cancelled) setError("WebSocket error");
    };
    return () => {
      cancelled = true;
      ws.onerror = null;
      ws.close();
    };
  }, [session]);

  async function onSend(event: FormEvent) {
    event.preventDefault();
    const text = body.trim();
    if (!text) return;
    setBody("");
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ body: text }));
      return;
    }
    await authed(session, "/api/messenger/messages", {
      method: "POST",
      body: JSON.stringify({ body: text }),
    });
  }

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Messenger</h2>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <div
        style={{
          minHeight: "40vh",
          maxHeight: "50vh",
          overflow: "auto",
          border: "1px solid rgba(242,247,245,0.15)",
          padding: "0.75rem",
          marginBottom: "0.75rem",
        }}
      >
        {messages.map((m) => (
          <div key={m.id} style={{ marginBottom: "0.55rem" }}>
            <strong>{m.display_name}</strong>
            <span style={{ opacity: 0.65, fontSize: "0.8rem" }}> · {m.created_at}</span>
            <div>{m.body}</div>
          </div>
        ))}
      </div>
      <form onSubmit={onSend} style={{ display: "flex", gap: "0.5rem" }}>
        <input
          value={body}
          onChange={(e) => setBody(e.target.value)}
          style={{
            flex: 1,
            padding: "0.55rem 0.7rem",
            border: "1px solid rgba(242,247,245,0.25)",
            background: "rgba(255,255,255,0.06)",
            color: "#f2f7f5",
            font: "inherit",
          }}
          placeholder="Message the floor…"
        />
        <button type="submit" style={buttonStyle}>
          Send
        </button>
      </form>
    </section>
  );
}

export function ArchivesScreen({ session }: { session: AuthSession }) {
  const [items, setItems] = useState<ArchiveItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    authed(session, "/api/archives")
      .then((r) => r.json())
      .then((rows) => {
        if (!cancelled) setItems(rows);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load archives");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Archives</h2>
      <p style={{ opacity: 0.8 }}>Closed cleaning / job orders for today</p>
      {error ? <p style={{ color: "#ffb4a8" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0 }}>
        {items.map((item) => (
          <li key={`${item.kind}-${item.id}`} style={{ padding: "0.45rem 0", borderBottom: "1px solid rgba(242,247,245,0.1)" }}>
            {item.kind} · {item.label} · {item.status}
          </li>
        ))}
        {items.length === 0 ? <li style={{ opacity: 0.7 }}>No archived items yet</li> : null}
      </ul>
    </section>
  );
}
