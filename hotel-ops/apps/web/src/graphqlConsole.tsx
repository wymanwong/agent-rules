import { FormEvent, useEffect, useState } from "react";
import type { AuthSession } from "./auth";
import { apiBase } from "./config";
import { panel } from "./ui";

const DEFAULT_QUERY = `{
  me { id email displayName role }
  property { id name timezone }
  dashboard { openCleaningOrders pendingJobs openServiceOrders }
  pushStatus { fcmConfigured deviceCount inboxCount }
}`;

export function GraphQLConsole({ session }: { session: AuthSession }) {
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [result, setResult] = useState<string>("");
  const [schema, setSchema] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`${apiBase()}/api/graphql/schema`, {
      headers: { Authorization: `Bearer ${session.token}` },
    })
      .then(async (res) => {
        if (!res.ok) throw new Error(`Schema failed (${res.status})`);
        return res.json();
      })
      .then((data) => {
        if (!cancelled) setSchema(JSON.stringify(data, null, 2));
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Schema load failed");
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <section style={panel}>
      <h2 style={{ marginTop: 0 }}>GraphQL</h2>
      <p className="ho-muted">Read-only subset — mutations stay on REST</p>
      <form
        onSubmit={async (e: FormEvent) => {
          e.preventDefault();
          setError(null);
          try {
            const response = await fetch(`${apiBase()}/api/graphql`, {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${session.token}`,
              },
              body: JSON.stringify({ query }),
            });
            const payload = await response.json();
            if (!response.ok) {
              throw new Error(payload.detail || `GraphQL failed (${response.status})`);
            }
            setResult(JSON.stringify(payload, null, 2));
          } catch (err) {
            setError(err instanceof Error ? err.message : "Query failed");
          }
        }}
      >
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          rows={10}
          style={{
            width: "100%",
            fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
            fontSize: "0.85rem",
            padding: "0.75rem",
            borderRadius: 8,
            border: "1px solid var(--color-border)",
            background: "var(--color-muted)",
            color: "var(--color-foreground)",
          }}
        />
        <button type="submit" className="ho-btn ho-btn-primary" style={{ marginTop: "0.75rem" }}>
          Run query
        </button>
      </form>
      {error ? <p style={{ color: "var(--color-destructive)" }}>{error}</p> : null}
      {result ? (
        <pre
          style={{
            marginTop: "1rem",
            padding: "0.75rem",
            borderRadius: 8,
            background: "var(--color-muted)",
            overflow: "auto",
            fontSize: "0.8rem",
          }}
        >
          {result}
        </pre>
      ) : null}
      {schema ? (
        <>
          <h3>Schema</h3>
          <pre
            style={{
              padding: "0.75rem",
              borderRadius: 8,
              background: "var(--color-muted)",
              overflow: "auto",
              fontSize: "0.75rem",
            }}
          >
            {schema}
          </pre>
        </>
      ) : null}
    </section>
  );
}
