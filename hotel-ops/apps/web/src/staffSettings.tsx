import { FormEvent, useEffect, useState } from "react";
import type { AuthSession } from "./auth";
import { inputStyle, panel, tdStyle, thStyle } from "./ui";
import { apiBase } from "./config";

type StaffMember = {
  id: string;
  email: string;
  display_name: string;
  role: string;
};

type PropertySettings = {
  id: string;
  name: string;
  timezone: string;
  notes: string;
};

async function authed(session: AuthSession, path: string, init?: RequestInit) {
  const response = await fetch(`${apiBase()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.token}`,
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

export function StaffDirectory({ session }: { session: AuthSession }) {
  const [rows, setRows] = useState<StaffMember[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [email, setEmail] = useState("new.attendant@example.com");
  const [name, setName] = useState("New Attendant");
  const [role, setRole] = useState("attendant");

  async function reload() {
    setRows((await authed(session, "/api/staff")) as StaffMember[]);
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load staff");
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Staff directory</h2>
      <p className="ho-muted">People assigned to this property</p>
      <form
        className="ho-toolbar"
        onSubmit={async (e: FormEvent) => {
          e.preventDefault();
          setError(null);
          try {
            await authed(session, "/api/staff", {
              method: "POST",
              body: JSON.stringify({
                email,
                display_name: name,
                role,
                password: "password",
              }),
            });
            await reload();
          } catch (err) {
            setError(err instanceof Error ? err.message : "Create failed");
          }
        }}
      >
        <input value={name} onChange={(e) => setName(e.target.value)} style={inputStyle} />
        <input value={email} onChange={(e) => setEmail(e.target.value)} style={inputStyle} />
        <select className="ho-select" value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="attendant">attendant</option>
          <option value="inspector">inspector</option>
          <option value="supervisor">supervisor</option>
        </select>
        <button type="submit" className="ho-btn ho-btn-primary">
          Add staff
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            {["Name", "Email", "Role"].map((h) => (
              <th key={h} style={thStyle}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td style={tdStyle}>{row.display_name}</td>
              <td style={tdStyle}>{row.email}</td>
              <td style={tdStyle}>{row.role}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export function PropertySettingsScreen({ session }: { session: AuthSession }) {
  const [settings, setSettings] = useState<PropertySettings | null>(null);
  const [name, setName] = useState("");
  const [timezone, setTimezone] = useState("Asia/Macau");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let cancelled = false;
    authed(session, "/api/property/settings")
      .then((data) => {
        if (cancelled) return;
        const row = data as PropertySettings;
        setSettings(row);
        setName(row.name);
        setTimezone(row.timezone);
        setNotes(row.notes);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load settings");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Property settings</h2>
      <p className="ho-muted">Timezone and display name for {settings?.id ?? "…"}</p>
      <form
        className="ho-toolbar"
        style={{ flexDirection: "column", alignItems: "stretch", maxWidth: 420 }}
        onSubmit={async (e: FormEvent) => {
          e.preventDefault();
          setError(null);
          setSaved(false);
          try {
            const next = (await authed(session, "/api/property/settings", {
              method: "PATCH",
              body: JSON.stringify({ name, timezone, notes }),
            })) as PropertySettings;
            setSettings(next);
            setSaved(true);
          } catch (err) {
            setError(err instanceof Error ? err.message : "Save failed");
          }
        }}
      >
        <label>
          Name
          <input value={name} onChange={(e) => setName(e.target.value)} style={{ ...inputStyle, width: "100%" }} />
        </label>
        <label>
          Timezone
          <input
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}
            style={{ ...inputStyle, width: "100%" }}
          />
        </label>
        <label>
          Notes
          <input value={notes} onChange={(e) => setNotes(e.target.value)} style={{ ...inputStyle, width: "100%" }} />
        </label>
        <button type="submit" className="ho-btn ho-btn-primary" style={{ alignSelf: "flex-start" }}>
          Save
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      {saved ? <p className="ho-muted">Saved</p> : null}
      <h3>Change password</h3>
      <PasswordForm session={session} />
    </section>
  );
}

function PasswordForm({ session }: { session: AuthSession }) {
  const [current, setCurrent] = useState("password");
  const [next, setNext] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  return (
    <form
      className="ho-toolbar"
      onSubmit={async (e: FormEvent) => {
        e.preventDefault();
        setError(null);
        setMessage(null);
        try {
          await authed(session, "/api/me/password", {
            method: "POST",
            body: JSON.stringify({ current_password: current, new_password: next }),
          });
          setMessage("Password updated");
          setNext("");
        } catch (err) {
          setError(err instanceof Error ? err.message : "Update failed");
        }
      }}
    >
      <input
        type="password"
        value={current}
        onChange={(e) => setCurrent(e.target.value)}
        placeholder="Current"
        style={inputStyle}
      />
      <input
        type="password"
        value={next}
        onChange={(e) => setNext(e.target.value)}
        placeholder="New (6+)"
        style={inputStyle}
        required
        minLength={6}
      />
      <button type="submit" className="ho-btn ho-btn-primary">
        Update password
      </button>
      {error ? <span style={{ color: "var(--color-destructive)" }}>{error}</span> : null}
      {message ? <span className="ho-muted">{message}</span> : null}
    </form>
  );
}

export function SearchScreen({ session }: { session: AuthSession }) {
  const [q, setQ] = useState("Harbour");
  const [hits, setHits] = useState<Array<{ kind: string; id: string; title: string; detail: string }>>([]);
  const [error, setError] = useState<string | null>(null);

  async function run(event?: FormEvent) {
    event?.preventDefault();
    setError(null);
    try {
      setHits(
        (await authed(session, `/api/search?q=${encodeURIComponent(q)}`)) as Array<{
          kind: string;
          id: string;
          title: string;
          detail: string;
        }>,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    }
  }

  useEffect(() => {
    run().catch(() => undefined);
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>Search</h2>
      <form className="ho-toolbar" onSubmit={run}>
        <input value={q} onChange={(e) => setQ(e.target.value)} style={{ ...inputStyle, minWidth: "16rem" }} />
        <button type="submit" className="ho-btn ho-btn-primary">
          Search
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      <ul style={{ listStyle: "none", padding: 0 }}>
        {hits.map((hit) => (
          <li key={`${hit.kind}-${hit.id}`} style={{ padding: "0.45rem 0", borderBottom: "1px solid var(--color-border)" }}>
            {hit.kind} · {hit.title} · {hit.detail}
          </li>
        ))}
        {hits.length === 0 ? <li className="ho-muted">No matches</li> : null}
      </ul>
    </section>
  );
}
