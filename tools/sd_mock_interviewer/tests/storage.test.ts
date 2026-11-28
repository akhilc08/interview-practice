// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { boardForStorage, saveJSON } from "../src/storage";

afterEach(() => vi.restoreAllMocks());

describe("saveJSON", () => {
  it("reports failure when storage is full", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("full", "QuotaExceededError");
    });
    expect(saveJSON("k", { a: 1 })).toBe(false);
  });
  it("reports success when the write works", () => {
    expect(saveJSON("k", { a: 1 })).toBe(true);
  });
});

describe("boardForStorage", () => {
  it("drops deleted elements and files no live image uses", () => {
    const out = boardForStorage(
      [
        { id: "i1", type: "image", fileId: "f1", isDeleted: false },
        { id: "i2", type: "image", fileId: "f2", isDeleted: true },
        { id: "r", type: "rectangle", isDeleted: false },
      ],
      { f1: { id: "f1" }, f2: { id: "f2" }, f3: { id: "f3" } },
    );
    expect(out.elements.map((e) => e.id)).toEqual(["i1", "r"]);
    expect(Object.keys(out.files)).toEqual(["f1"]);
  });
});
