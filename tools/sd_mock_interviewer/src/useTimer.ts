import { useCallback, useEffect, useRef, useState } from "react";
import { clockNote, loadTimer, pause, play, remaining, resetTimer, setRemaining, type TimerState } from "./timer";
import { loadJSON, saveJSON } from "./storage";

export const TIMER_KEY = "sdmi.timer";

export function useTimer() {
  const [timer, setTimer] = useState<TimerState>(() => loadTimer(loadJSON<unknown>(TIMER_KEY, null)));
  const [now, setNow] = useState(() => Date.now());
  const ref = useRef(timer);
  ref.current = timer;

  useEffect(() => {
    saveJSON(TIMER_KEY, timer);
  }, [timer]);

  useEffect(() => {
    if (timer.since == null) return;
    const t = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(t);
  }, [timer.since]);

  const update = useCallback((f: (t: TimerState, now: number) => TimerState) => {
    const at = Date.now();
    setNow(at);
    setTimer((t) => f(t, at));
  }, []);

  const toggle = useCallback(() => update((t, at) => (t.since == null ? play(t, at) : pause(t, at))), [update]);
  const set = useCallback((ms: number) => update((t, at) => setRemaining(t, ms, at)), [update]);
  const reset = useCallback(() => update((t) => resetTimer(t)), [update]);
  const note = useCallback(() => clockNote(ref.current, Date.now()), []);

  return { left: remaining(timer, now), running: timer.since != null, toggle, set, reset, note };
}
