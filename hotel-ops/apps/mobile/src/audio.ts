/** Local audio on status change — stub until PR-07 wires real assets. */
export function playStatusCue(kind: "started" | "paused" | "completed"): void {
  console.log(`[audio-stub] ${kind}`);
}
