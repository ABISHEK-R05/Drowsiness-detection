// Same per-frame state rule as the original Python implementation.
export const THRESHOLD = 20;
export const COOLDOWN_MS = 1000;
export function nextDetection(previous, faces, eyes) {
  const missed = faces > 0 && eyes === 0 ? Math.min(previous + 1, THRESHOLD) : 0;
  return {missed, state: faces === 0 ? 'no-face' : eyes > 0 ? 'eyes' : missed === THRESHOLD ? 'alert' : 'missing'};
}
export function shouldBeep(state, now, lastAlarm) { return state === 'alert' && now-lastAlarm >= COOLDOWN_MS; }
