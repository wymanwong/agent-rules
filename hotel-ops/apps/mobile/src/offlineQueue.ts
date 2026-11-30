import type { OfflineAction, OfflineQueueItem } from "./types";

export const OFFLINE_QUEUE_KEY = "hotelops.offline.queue";

export function serializeQueue(items: OfflineQueueItem[]): string {
  return JSON.stringify(items);
}

export function parseQueue(raw: string | null | undefined): OfflineQueueItem[] {
  if (!raw) return [];
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    throw new Error("offline queue is not valid JSON");
  }
  if (!Array.isArray(parsed)) {
    throw new Error("offline queue must be an array");
  }
  return parsed.map(parseItem);
}

function parseItem(value: unknown): OfflineQueueItem {
  if (!value || typeof value !== "object") {
    throw new Error("offline queue item must be an object");
  }
  const row = value as Record<string, unknown>;
  const action = row.action;
  if (action !== "start" && action !== "pause" && action !== "resume" && action !== "complete") {
    throw new Error(`invalid offline action: ${String(action)}`);
  }
  if (typeof row.id !== "string" || !row.id) {
    throw new Error("offline queue item missing id");
  }
  if (typeof row.order_id !== "string" || !row.order_id) {
    throw new Error("offline queue item missing order_id");
  }
  if (typeof row.created_at !== "string" || !row.created_at) {
    throw new Error("offline queue item missing created_at");
  }
  const attempts = typeof row.attempts === "number" ? row.attempts : 0;
  return {
    id: row.id,
    order_id: row.order_id,
    action: action as OfflineAction,
    created_at: row.created_at,
    attempts,
  };
}

export function enqueue(
  items: OfflineQueueItem[],
  input: { order_id: string; action: OfflineAction; now?: Date },
): OfflineQueueItem[] {
  const now = input.now ?? new Date();
  const next: OfflineQueueItem = {
    id: `oq-${now.getTime()}-${items.length + 1}`,
    order_id: input.order_id,
    action: input.action,
    created_at: now.toISOString(),
    attempts: 0,
  };
  return [...items, next];
}

export function peekReady(items: OfflineQueueItem[]): OfflineQueueItem | null {
  return items[0] ?? null;
}

export type SyncPayloadItem = {
  client_id: string;
  order_id: string;
  action: OfflineAction;
};

export function toSyncPayload(items: OfflineQueueItem[]): SyncPayloadItem[] {
  return items.map((item) => ({
    client_id: item.id,
    order_id: item.order_id,
    action: item.action,
  }));
}

/** Drop items whose client_id was acknowledged (applied or replayed). */
export function acknowledge(
  items: OfflineQueueItem[],
  ackedClientIds: string[],
): OfflineQueueItem[] {
  const done = new Set(ackedClientIds);
  return items.filter((item) => !done.has(item.id));
}

export function markAttempt(items: OfflineQueueItem[], clientId: string): OfflineQueueItem[] {
  return items.map((item) =>
    item.id === clientId ? { ...item, attempts: item.attempts + 1 } : item,
  );
}
