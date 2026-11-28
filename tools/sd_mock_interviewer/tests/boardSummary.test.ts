import { describe, expect, it } from "vitest";
import { summarizeBoard } from "../src/boardSummary";

const rect = (id: string, extra: object = {}) => ({ id, type: "rectangle", isDeleted: false, ...extra });
const text = (id: string, t: string, containerId: string | null = null, extra: object = {}) => ({
  id, type: "text", text: t, containerId, isDeleted: false, ...extra,
});
const arrow = (id: string, from: string | null, to: string | null) => ({
  id, type: "arrow", isDeleted: false,
  startBinding: from ? { elementId: from } : null,
  endBinding: to ? { elementId: to } : null,
});

describe("summarizeBoard", () => {
  it("says the board is empty when there are no elements", () => {
    expect(summarizeBoard([])).toBe("(board is empty)");
  });

  it("ignores deleted elements", () => {
    expect(summarizeBoard([rect("a", { isDeleted: true })])).toBe("(board is empty)");
  });

  it("lists a shape with its bound label", () => {
    const out = summarizeBoard([rect("a"), text("t", "API Gateway", "a")]);
    expect(out).toContain('[rectangle] "API Gateway"');
  });

  it("lists standalone text", () => {
    expect(summarizeBoard([text("t", "QPS ~ 10k")])).toContain('[text] "QPS ~ 10k"');
  });

  it("lists arrows between labeled shapes, with the arrow's own label", () => {
    const out = summarizeBoard([
      rect("c"), text("t1", "Client", "c"),
      rect("g"), text("t2", "API Gateway", "g"),
      arrow("x", "c", "g"), text("t3", "HTTPS", "x"),
    ]);
    expect(out).toContain('"Client" -> "API Gateway" (HTTPS)');
  });

  it("counts unlabeled shapes", () => {
    expect(summarizeBoard([rect("a"), rect("b")])).toContain("+ 2 unlabeled shapes");
  });

  it("names a loose arrow end as unconnected", () => {
    const out = summarizeBoard([rect("c"), text("t1", "Client", "c"), arrow("x", "c", null)]);
    expect(out).toContain('"Client" -> (nothing)');
  });
});
