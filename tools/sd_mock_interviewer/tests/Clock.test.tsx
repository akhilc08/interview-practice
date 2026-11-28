// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Clock } from "../src/Clock";

afterEach(cleanup);

function setup(left = 45 * 60_000, running = false) {
  const props = { left, running, onToggle: vi.fn(), onSet: vi.fn(), onReset: vi.fn() };
  render(<Clock {...props} />);
  return props;
}

const edit = (value: string) => {
  fireEvent.click(screen.getByRole("button", { name: "45:00" }));
  const input = screen.getByLabelText(/time left/i);
  fireEvent.change(input, { target: { value } });
  return input;
};

describe("Clock", () => {
  it("sets the typed time on Enter", () => {
    const p = setup();
    fireEvent.keyDown(edit("30"), { key: "Enter" });
    expect(p.onSet).toHaveBeenCalledWith(30 * 60_000);
    expect(screen.queryByLabelText(/time left/i)).toBeNull();
  });

  it("keeps editing and marks the field on invalid input", () => {
    const p = setup();
    const input = edit("abc");
    fireEvent.keyDown(input, { key: "Enter" });
    expect(p.onSet).not.toHaveBeenCalled();
    expect(input.getAttribute("aria-invalid")).toBe("true");
  });

  it("applies a valid time when clicking away", () => {
    const p = setup();
    fireEvent.blur(edit("10:30"));
    expect(p.onSet).toHaveBeenCalledWith(10.5 * 60_000);
  });

  it("does not apply the typed time on Escape, even if blur follows", () => {
    const p = setup();
    const input = edit("12");
    fireEvent.keyDown(input, { key: "Escape" });
    fireEvent.blur(input);
    expect(p.onSet).not.toHaveBeenCalled();
  });

  it("shows pause while running and calls toggle and reset", () => {
    const p = setup(45 * 60_000, true);
    fireEvent.click(screen.getByRole("button", { name: "Pause timer" }));
    fireEvent.click(screen.getByRole("button", { name: "Reset timer" }));
    expect(p.onToggle).toHaveBeenCalledOnce();
    expect(p.onReset).toHaveBeenCalledOnce();
  });
});
