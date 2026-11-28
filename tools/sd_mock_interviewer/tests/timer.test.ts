import { describe, expect, it } from "vitest";
import {
  DEFAULT_TIMER,
  clockNote,
  loadTimer,
  parseDuration,
  pause,
  play,
  remaining,
  resetTimer,
  setRemaining,
  used,
} from "../src/timer";

const MIN = 60_000;

describe("timer", () => {
  it("starts stopped at 45 minutes", () => {
    expect(remaining(DEFAULT_TIMER, 1_000)).toBe(45 * MIN);
    expect(DEFAULT_TIMER.since).toBeNull();
  });

  it("counts down only while playing", () => {
    let t = play(DEFAULT_TIMER, 0);
    expect(used(t, 5 * MIN)).toBe(5 * MIN);
    t = pause(t, 5 * MIN);
    expect(used(t, 20 * MIN)).toBe(5 * MIN);
    t = play(t, 20 * MIN);
    expect(remaining(t, 22 * MIN)).toBe(38 * MIN);
  });

  it("ignores play while playing and pause while paused", () => {
    const t = play(DEFAULT_TIMER, 0);
    expect(play(t, 3 * MIN)).toBe(t);
    expect(pause(DEFAULT_TIMER, 3 * MIN)).toBe(DEFAULT_TIMER);
  });

  it("goes negative after time runs out", () => {
    expect(remaining(play(DEFAULT_TIMER, 0), 46 * MIN)).toBe(-1 * MIN);
  });

  it("sets the time left to what was typed, keeping time already used", () => {
    const t = setRemaining(play(DEFAULT_TIMER, 0), 10 * MIN, 30 * MIN);
    expect(remaining(t, 30 * MIN)).toBe(10 * MIN);
    expect(used(t, 30 * MIN)).toBe(30 * MIN);
    expect(t.since).not.toBeNull();
  });

  it("resets to the last time typed, stopped", () => {
    const t = setRemaining(play(DEFAULT_TIMER, 0), 20 * MIN, 10 * MIN);
    const r = resetTimer(t);
    expect(remaining(r, 99 * MIN)).toBe(20 * MIN);
    expect(r.since).toBeNull();
  });

  it("parses minutes, m:ss and h:mm:ss", () => {
    expect(parseDuration("30")).toBe(30 * MIN);
    expect(parseDuration(" 5:30 ")).toBe(5 * MIN + 30_000);
    expect(parseDuration("1:15:00")).toBe(75 * MIN);
    expect(parseDuration("2.5")).toBe(2.5 * MIN);
  });

  it("rejects empty, zero, malformed and over-10-hour input", () => {
    for (const bad of ["", "0", "0:00", "abc", "5:75", "-3", "601", "1:2:3:4"]) {
      expect(parseDuration(bad), bad).toBeNull();
    }
  });

  it("describes the clock for the interviewer", () => {
    expect(clockNote(DEFAULT_TIMER, 0)).toBe("timer not started (45 min set)");
    const running = play(DEFAULT_TIMER, 0);
    expect(clockNote(running, 12 * MIN)).toBe("12 of 45 min used, running");
    expect(clockNote(pause(running, 12 * MIN), 30 * MIN)).toBe("12 of 45 min used, paused");
    expect(clockNote(running, 50 * MIN)).toBe("50 of 45 min used, running, over time");
  });

  it("loads saved state and falls back on junk", () => {
    const t = play(DEFAULT_TIMER, 7);
    expect(loadTimer(JSON.parse(JSON.stringify(t)))).toEqual(t);
    expect(loadTimer(null)).toEqual(DEFAULT_TIMER);
    expect(loadTimer({ durationMs: "x" })).toEqual(DEFAULT_TIMER);
    expect(loadTimer({ durationMs: 1, usedMs: -5, baseMs: 1, since: null })).toEqual(DEFAULT_TIMER);
  });
});
