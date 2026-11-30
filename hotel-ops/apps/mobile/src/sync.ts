import AsyncStorage from "@react-native-async-storage/async-storage";
import { syncOfflineActions } from "./api";
import {
  OFFLINE_QUEUE_KEY,
  acknowledge,
  markAttempt,
  parseQueue,
  serializeQueue,
  toSyncPayload,
} from "./offlineQueue";
import type { AuthSession } from "./types";

export async function flushOfflineQueue(session: AuthSession): Promise<{
  remaining: number;
  synced: number;
}> {
  const raw = await AsyncStorage.getItem(OFFLINE_QUEUE_KEY);
  let queue = parseQueue(raw);
  if (queue.length === 0) {
    return { remaining: 0, synced: 0 };
  }
  try {
    const result = await syncOfflineActions(session, toSyncPayload(queue));
    const acked = result.results.map((r) => r.client_id);
    queue = acknowledge(queue, acked);
    await AsyncStorage.setItem(OFFLINE_QUEUE_KEY, serializeQueue(queue));
    return { remaining: queue.length, synced: acked.length };
  } catch {
    const head = queue[0];
    if (head) {
      queue = markAttempt(queue, head.id);
      await AsyncStorage.setItem(OFFLINE_QUEUE_KEY, serializeQueue(queue));
    }
    throw new Error("offline sync failed");
  }
}
