import { expect, it } from "vitest";

it("points Excalidraw's font path at the folder the app script is served from", async () => {
  (globalThis as { window?: unknown }).window = globalThis;
  await import("../src/assetPath");
  const p = (globalThis as { EXCALIDRAW_ASSET_PATH?: string }).EXCALIDRAW_ASSET_PATH;
  expect(p).toMatch(/\/src\/$/);
});
