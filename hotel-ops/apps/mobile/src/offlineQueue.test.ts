import { describe, expect, it } from "vitest";
import {
  acknowledge,
  enqueue,
  markAttempt,
  parseQueue,
  peekReady,
  serializeQueue,
  toSyncPayload,
} from "./offlineQueue";

describe("offlineQueue serializer", () => {
  it("round-trips empty and populated queues", () => {
    expect(parseQueue(serializeQueue([]))).toEqual([]);
    const now = new Date("2026-11-30T00:00:00.000Z");
    const seeded = enqueue([], {
      order_id: "co-1",
      action: "complete",
      now,
    });
    const raw = serializeQueue(seeded);
    expect(parseQueue(raw)).toEqual([
      {
        id: `oq-${now.getTime()}-1`,
        order_id: "co-1",
        action: "complete",
        created_at: "2026-11-30T00:00:00.000Z",
        attempts: 0,
      },
    ]);
  });

  it("rejects corrupt payloads", () => {
    expect(() => parseQueue("{")).toThrow(/valid JSON/);
    expect(() => parseQueue("{}")).toThrow(/array/);
    expect(() => parseQueue(JSON.stringify([{ id: "x" }]))).toThrow(/invalid offline action/);
  });

  it("peekReady returns FIFO head without mutating", () => {
    const q = enqueue(
      enqueue([], { order_id: "a", action: "start", now: new Date("2026-11-30T00:00:00.000Z") }),
      { order_id: "b", action: "pause", now: new Date("2026-11-30T00:00:01.000Z") },
    );
    expect(peekReady(q)?.order_id).toBe("a");
    expect(q).toHaveLength(2);
  });

  it("builds sync payload and acknowledges idempotently", () => {
    const now = new Date("2026-11-30T00:00:00.000Z");
    const q = enqueue([], { order_id: "co-9", action: "complete", now });
    const payload = toSyncPayload(q);
    expect(payload).toEqual([
      { client_id: `oq-${now.getTime()}-1`, order_id: "co-9", action: "complete" },
    ]);
    const after = acknowledge(q, [payload[0].client_id]);
    expect(after).toEqual([]);
    // re-ack empty stays empty
    expect(acknowledge(after, [payload[0].client_id])).toEqual([]);
  });

  it("increments attempts on failed flush", () => {
    const now = new Date("2026-11-30T00:00:00.000Z");
    const q = enqueue([], { order_id: "co-9", action: "start", now });
    const next = markAttempt(q, q[0].id);
    expect(next[0].attempts).toBe(1);
  });
});
