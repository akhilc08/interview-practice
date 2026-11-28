/** Browser storage that never throws (private windows, blocked storage). */
export function loadJSON<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw == null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback;
  }
}

/** Returns false when the write failed (storage full or blocked). */
export function saveJSON(key: string, value: unknown): boolean {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

type StoredElement = { id: string; type: string; isDeleted?: boolean; fileId?: string | null };

/** What to persist for the board: live elements, and only the image files those elements still use. */
export function boardForStorage<E extends StoredElement, F>(
  elements: readonly E[],
  files: Record<string, F>,
): { elements: E[]; files: Record<string, F> } {
  const live = elements.filter((e) => !e.isDeleted);
  const used = new Set(live.filter((e) => e.type === "image" && e.fileId).map((e) => e.fileId as string));
  const kept: Record<string, F> = {};
  for (const id of used) if (id in files) kept[id] = files[id];
  return { elements: live, files: kept };
}

export function removeKeys(keys: string[]): void {
  for (const k of keys) {
    try {
      localStorage.removeItem(k);
    } catch {
      /* ignore */
    }
  }
}
