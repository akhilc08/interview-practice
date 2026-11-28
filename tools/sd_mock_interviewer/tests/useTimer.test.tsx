// @vitest-environment jsdom
import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useTimer, TIMER_KEY } from "../src/useTimer";

beforeEach(() => {
  localStorage.clear();
  vi.useFakeTimers();
  vi.setSystemTime(0);
});
afterEach(() => vi.useRealTimers());

describe("useTimer", () => {
  it("plays, pauses and keeps its state across a reload", () => {
    const { result, unmount } = renderHook(() => useTimer());
    act(() => result.current.toggle());
    act(() => vi.advanceTimersByTime(60_000));
    expect(result.current.left).toBe(44 * 60_000);
    act(() => result.current.toggle());
    act(() => vi.advanceTimersByTime(60_000));
    expect(result.current.left).toBe(44 * 60_000);
    unmount();
    expect(localStorage.getItem(TIMER_KEY)).not.toBeNull();
    const again = renderHook(() => useTimer());
    expect(again.result.current.left).toBe(44 * 60_000);
    expect(again.result.current.running).toBe(false);
  });

  it("sets the time left and resets back to it", () => {
    const { result } = renderHook(() => useTimer());
    act(() => result.current.set(20 * 60_000));
    act(() => result.current.toggle());
    act(() => vi.advanceTimersByTime(5 * 60_000));
    expect(result.current.left).toBe(15 * 60_000);
    act(() => result.current.reset());
    expect(result.current.left).toBe(20 * 60_000);
    expect(result.current.running).toBe(false);
  });
});
