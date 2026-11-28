import { describe, expect, it } from "vitest";
import { buildTurns, INTERVIEWER_RULES, GRADE_REQUEST, type Turn } from "../src/interview";

const bytes = (turns: Turn[]) => turns.reduce((n, t) => n + new TextEncoder().encode(t.content).length, 0);

describe("buildTurns", () => {
  it("starts with the interviewer rules", () => {
    const turns = buildTurns([], "hi", "(board is empty)", "timer not started (45 min set)");
    expect(turns[0]).toEqual({ role: "user", content: INTERVIEWER_RULES });
  });

  it("ends with a user turn carrying the board summary, clock and message", () => {
    const turns = buildTurns([{ role: "assistant", content: "Which system?" }], "URL shortener", '- [rectangle] "DB"', "12 of 45 min used, running");
    const last = turns[turns.length - 1];
    expect(last.role).toBe("user");
    expect(last.content).toContain('- [rectangle] "DB"');
    expect(last.content).toContain("[Clock: 12 of 45 min used, running]");
    expect(last.content).toContain("URL shortener");
  });

  it("keeps history in order between rules and the new message", () => {
    const history: Turn[] = [
      { role: "assistant", content: "A1" },
      { role: "user", content: "U1" },
      { role: "assistant", content: "A2" },
    ];
    const turns = buildTurns(history, "U2", "(board is empty)", "3 of 45 min used, running");
    expect(turns.map((t) => t.content).slice(1, 4)).toEqual(["A1", "U1", "A2"]);
  });

  it("trims oldest history to fit the byte budget, keeping rules first and user turns at both ends", () => {
    const history: Turn[] = [];
    for (let i = 0; i < 50; i++) {
      history.push({ role: "assistant", content: "a".repeat(400) });
      history.push({ role: "user", content: "u".repeat(400) });
    }
    const budget = new TextEncoder().encode(INTERVIEWER_RULES).length + 3000;
    const turns = buildTurns(history, "next", "(board is empty)", "5 of 45 min used, running", budget);
    expect(bytes(turns)).toBeLessThanOrEqual(budget);
    expect(turns[0].content).toBe(INTERVIEWER_RULES);
    expect(turns[0].role).toBe("user");
    expect(turns[turns.length - 1].role).toBe("user");
    expect(turns.length).toBeGreaterThan(2);
  });

  it("has a grade request that asks for a verdict", () => {
    expect(GRADE_REQUEST).toMatch(/hire/i);
  });
});
