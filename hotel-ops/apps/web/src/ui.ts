import type { CSSProperties } from "react";

/** Shared inline tokens for screens not yet on CSS classes. */
export const panel: CSSProperties = {
  padding: "var(--space-2xl)",
  maxWidth: 1100,
  margin: "0 auto",
  background: "var(--color-card)",
  border: "1px solid var(--color-border)",
  borderRadius: 12,
  boxShadow: "var(--shadow-sm)",
  color: "var(--color-foreground)",
};

export const buttonStyle: CSSProperties = {
  padding: "0.55rem 0.9rem",
  minHeight: 44,
  border: "1px solid var(--color-border)",
  borderRadius: 8,
  background: "var(--color-muted)",
  color: "var(--color-foreground)",
  font: "inherit",
  fontWeight: 600,
  cursor: "pointer",
};

export const primaryButtonStyle: CSSProperties = {
  ...buttonStyle,
  background: "var(--color-accent)",
  color: "var(--color-on-accent)",
  borderColor: "var(--color-accent)",
};

export const inputStyle: CSSProperties = {
  padding: "0.55rem 0.75rem",
  minHeight: 44,
  borderRadius: 8,
  border: "1px solid var(--color-border)",
  background: "var(--color-card)",
  color: "var(--color-foreground)",
  font: "inherit",
};

export const thStyle: CSSProperties = {
  textAlign: "left",
  padding: "0.5rem 0.65rem",
  borderBottom: "1px solid var(--color-border)",
  background: "var(--color-muted)",
  position: "sticky",
  top: 0,
};

export const tdStyle: CSSProperties = {
  padding: "0.45rem 0.65rem",
  borderBottom: "1px solid var(--color-border)",
  fontSize: "0.9rem",
};

export const errorStyle: CSSProperties = {
  color: "var(--color-destructive)",
  margin: 0,
};

export const mutedStyle: CSSProperties = {
  color: "var(--color-muted-foreground)",
  margin: 0,
};
