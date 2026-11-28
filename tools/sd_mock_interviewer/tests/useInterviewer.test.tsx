// @vitest-environment jsdom
import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GREETING, useInterviewer, type BoardSnapshot } from "../src/useInterviewer";

type Opts = { signal?: AbortSignal; images?: Blob[]; onText?: (u: { text: string }) => void };

function fakeSample(impl: (turns: unknown, opts: Opts) => Promise<{ text: string; truncated: boolean }>) {
  const fn = vi.fn(impl) as unknown as ReturnType<typeof vi.fn> & { limits: () => Promise<unknown> };
  fn.limits = async () => ({ maxPromptBytes: 262144, images: { maxCount: 5 } });
  return fn;
}

const board = (image: () => Promise<Blob | null> = async () => new Blob(["png"])): BoardSnapshot => ({
  elements: [{ id: "a", type: "rectangle" }],
  image,
});

beforeEach(() => localStorage.clear());
afterEach(() => {
  delete (window as { claude?: unknown }).claude;
});

async function setup(sample: ReturnType<typeof fakeSample>, snap: BoardSnapshot = board()) {
  (window as { claude?: unknown }).claude = { use: async () => sample };
  const hook = renderHook(() => useInterviewer(() => snap, () => "7 of 30 min used, paused"));
  await waitFor(() => expect(hook.result.current.status).toBe("ready"));
  return hook;
}

describe("useInterviewer", () => {
  it("drops a cancelled reply's partial text when the interview is reset mid-stream", async () => {
    const sample = fakeSample(
      (_t, opts) =>
        new Promise((_res, rej) => {
          opts.onText?.({ text: "partial" });
          opts.signal?.addEventListener("abort", () => rej({ code: "cancelled", text: "partial" }));
        }),
    );
    const { result } = await setup(sample);
    act(() => result.current.send("hello"));
    await waitFor(() => expect(sample).toHaveBeenCalled());
    await act(async () => result.current.reset());
    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(result.current.messages).toEqual([GREETING]);
  });

  it("does not call Claude when Stop is pressed while the board picture is still exporting", async () => {
    let finishExport: (b: Blob) => void = () => {};
    const exporting = new Promise<Blob>((r) => (finishExport = r));
    const sample = fakeSample(async () => ({ text: "reply", truncated: false }));
    const { result } = await setup(sample, board(() => exporting));
    act(() => result.current.send("hello"));
    act(() => result.current.stop());
    await act(async () => finishExport(new Blob(["png"])));
    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(sample).not.toHaveBeenCalled();
  });

  it("does not add a reply to a new interview when reset happens during the board export", async () => {
    let finishExport: (b: Blob) => void = () => {};
    const exporting = new Promise<Blob>((r) => (finishExport = r));
    const sample = fakeSample(async () => ({ text: "old reply", truncated: false }));
    const { result } = await setup(sample, board(() => exporting));
    act(() => result.current.send("hello"));
    await act(async () => result.current.reset());
    await act(async () => finishExport(new Blob(["png"])));
    await waitFor(() => expect(result.current.status).toBe("ready"));
    expect(result.current.messages).toEqual([GREETING]);
  });

  it("sends text only after Claude reports images are unavailable", async () => {
    const sample = fakeSample(async (_t, opts) => {
      if (opts.images) throw { code: "images_unavailable", message: "no images" };
      return { text: "ok", truncated: false };
    });
    const { result } = await setup(sample);
    act(() => result.current.send("first"));
    await waitFor(() => expect(result.current.status).toBe("ready"));
    act(() => result.current.send("second"));
    await waitFor(() => expect(sample).toHaveBeenCalledTimes(2));
    expect((sample.mock.calls[1][1] as Opts).images).toBeUndefined();
  });

  it("tells the interviewer where the user's timer is", async () => {
    const sample = fakeSample(async () => ({ text: "ok", truncated: false }));
    const { result } = await setup(sample);
    act(() => result.current.send("hello"));
    await waitFor(() => expect(sample).toHaveBeenCalled());
    const turns = sample.mock.calls[0][0] as { content: string }[];
    expect(turns[turns.length - 1].content).toContain("[Clock: 7 of 30 min used, paused]");
  });
});
