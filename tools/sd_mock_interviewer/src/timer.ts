/** Interview countdown the candidate controls. `since` is when it last started playing (null = paused). */
export type TimerState = {
  durationMs: number; // total length; time left = durationMs - used
  usedMs: number; // time used before the current play stretch
  baseMs: number; // last length typed in; reset goes back to it
  since: number | null;
};

const MIN = 60_000;
const MAX_MS = 10 * 60 * MIN;

export const DEFAULT_TIMER: TimerState = { durationMs: 45 * MIN, usedMs: 0, baseMs: 45 * MIN, since: null };

export const used = (t: TimerState, now: number) => t.usedMs + (t.since == null ? 0 : Math.max(0, now - t.since));
export const remaining = (t: TimerState, now: number) => t.durationMs - used(t, now);

export const play = (t: TimerState, now: number): TimerState => (t.since != null ? t : { ...t, since: now });
export const pause = (t: TimerState, now: number): TimerState =>
  t.since == null ? t : { ...t, usedMs: used(t, now), since: null };

/** Makes the clock show `ms` left, keeping the time already used and whether it is playing. */
export const setRemaining = (t: TimerState, ms: number, now: number): TimerState => ({
  ...t,
  durationMs: used(t, now) + ms,
  baseMs: ms,
});

export const resetTimer = (t: TimerState): TimerState => ({ durationMs: t.baseMs, usedMs: 0, baseMs: t.baseMs, since: null });

/** "30" (minutes, decimals ok), "5:30" (m:ss) or "1:15:00" (h:mm:ss). Null when invalid, zero or over 10 hours. */
export function parseDuration(input: string): number | null {
  const s = input.trim();
  let ms: number;
  if (/^\d+(\.\d+)?$/.test(s)) ms = parseFloat(s) * MIN;
  else {
    const m = /^(?:(\d+):)?(\d+):(\d{2})$/.exec(s);
    if (!m) return null;
    const [h, mm, ss] = [Number(m[1] ?? 0), Number(m[2]), Number(m[3])];
    if (ss > 59 || (m[1] != null && mm > 59)) return null;
    ms = ((h * 60 + mm) * 60 + ss) * 1000;
  }
  return ms > 0 && ms <= MAX_MS ? Math.round(ms) : null;
}

/** One line telling the interviewer where the clock is. */
export function clockNote(t: TimerState, now: number): string {
  const u = used(t, now);
  const total = Math.round(t.durationMs / MIN);
  if (u === 0 && t.since == null) return `timer not started (${total} min set)`;
  const parts = [`${Math.floor(u / MIN)} of ${total} min used`, t.since == null ? "paused" : "running"];
  if (u > t.durationMs) parts.push("over time");
  return parts.join(", ");
}

export function loadTimer(v: unknown): TimerState {
  const t = v as Partial<TimerState> | null;
  const num = (x: unknown): x is number => typeof x === "number" && Number.isFinite(x);
  if (
    t &&
    num(t.durationMs) && t.durationMs > 0 &&
    num(t.usedMs) && t.usedMs >= 0 &&
    num(t.baseMs) && t.baseMs > 0 &&
    (t.since === null || num(t.since))
  ) {
    return { durationMs: t.durationMs, usedMs: t.usedMs, baseMs: t.baseMs, since: t.since };
  }
  return DEFAULT_TIMER;
}
