import { describe, expect, it } from "vitest";
import { enqueue, parseQueue, peekReady, serializeQueue } from "./offlineQueue";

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
});
