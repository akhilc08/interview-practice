import { describe, expect, it } from "vitest";
import { parseMarkdown, errorCopy, formatClock } from "../src/format";

describe("parseMarkdown", () => {
  it("splits paragraphs on blank lines", () => {
    const blocks = parseMarkdown("One.\n\nTwo.");
    expect(blocks).toEqual([
      { kind: "p", spans: [{ text: "One.", bold: false }] },
      { kind: "p", spans: [{ text: "Two.", bold: false }] },
    ]);
  });

  it("turns dash lines into a list", () => {
    const blocks = parseMarkdown("- a\n- b");
    expect(blocks).toEqual([
      { kind: "ul", items: [[{ text: "a", bold: false }], [{ text: "b", bold: false }]] },
    ]);
  });

  it("marks **bold** spans and leaves markup characters as plain text", () => {
    const blocks = parseMarkdown("**Verdict:** Hire <b>x</b>");
    expect(blocks[0]).toEqual({
      kind: "p",
      spans: [
        { text: "Verdict:", bold: true },
        { text: " Hire <b>x</b>", bold: false },
      ],
    });
  });

  it("strips leading # from heading lines into bold paragraphs", () => {
    expect(parseMarkdown("## Strengths")[0]).toEqual({ kind: "p", spans: [{ text: "Strengths", bold: true }] });
  });
});

describe("errorCopy", () => {
  it("explains a declined permission", () => {
    expect(errorCopy("not_granted")).toMatch(/Allow/);
  });
  it("says nothing for a cancel", () => {
    expect(errorCopy("cancelled")).toBe("");
  });
  it("treats unknown codes as a dropped connection", () => {
    expect(errorCopy("weird_code")).toBe(errorCopy("upstream_error"));
  });
});

describe("formatClock", () => {
  it("shows remaining minutes and seconds", () => {
    expect(formatClock(45 * 60 * 1000 - 61_000)).toBe("43:59");
  });
  it("shows overtime with a minus sign", () => {
    expect(formatClock(-65_000)).toBe("-1:05");
  });
});
