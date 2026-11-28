import { describe, expect, it } from "vitest";
import { clampSplit } from "../src/split";

describe("clampSplit", () => {
  it("returns the board fraction for a chat width inside the limits", () => {
    expect(clampSplit(300, 1000)).toBeCloseTo(0.7);
  });
  it("keeps the chat at least 260px wide", () => {
    expect(clampSplit(100, 1000)).toBeCloseTo(0.74);
  });
  it("keeps the board at least 360px wide", () => {
    expect(clampSplit(900, 1000)).toBeCloseTo(0.36);
  });
  it("falls back to 0.7 when the window is too small for both minimums", () => {
    expect(clampSplit(300, 500)).toBeCloseTo(0.7);
  });
});
