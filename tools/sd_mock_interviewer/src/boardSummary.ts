/** Turns Excalidraw elements into a short text list the interviewer can read. */
export interface ExcalidrawElementLike {
  id: string;
  type: string;
  isDeleted?: boolean;
  text?: string;
  containerId?: string | null;
  startBinding?: { elementId: string } | null;
  endBinding?: { elementId: string } | null;
}

const SHAPES = new Set(["rectangle", "ellipse", "diamond", "frame", "image", "embeddable", "iframe"]);
const LINES = new Set(["arrow", "line"]);
const clean = (s: string) => s.replace(/\s+/g, " ").trim();

export function summarizeBoard(elements: readonly ExcalidrawElementLike[]): string {
  const live = elements.filter((e) => !e.isDeleted);
  if (live.length === 0) return "(board is empty)";

  const labelOf = new Map<string, string>();
  for (const e of live) {
    if (e.type === "text" && e.containerId && e.text && clean(e.text)) {
      labelOf.set(e.containerId, clean(e.text));
    }
  }
  const byId = new Map(live.map((e) => [e.id, e]));
  const name = (id: string | undefined) => {
    if (!id) return "(nothing)";
    const label = labelOf.get(id);
    if (label) return `"${label}"`;
    const el = byId.get(id);
    return el ? `(unlabeled ${el.type})` : "(nothing)";
  };

  const lines: string[] = [];
  let unlabeled = 0;
  for (const e of live) {
    if (SHAPES.has(e.type)) {
      const label = labelOf.get(e.id);
      if (label) lines.push(`- [${e.type}] "${label}"`);
      else unlabeled++;
    } else if (e.type === "text" && !e.containerId && e.text && clean(e.text)) {
      lines.push(`- [text] "${clean(e.text)}"`);
    }
  }
  for (const e of live) {
    if (!LINES.has(e.type)) continue;
    const from = e.startBinding?.elementId;
    const to = e.endBinding?.elementId;
    if (!from && !to) {
      const label = labelOf.get(e.id);
      if (label) lines.push(`- [${e.type}] "${label}" (not connected)`);
      continue;
    }
    const label = labelOf.get(e.id);
    lines.push(`- ${name(from)} -> ${name(to)}${label ? ` (${label})` : ""}`);
  }
  if (unlabeled > 0) lines.push(`+ ${unlabeled} unlabeled shape${unlabeled === 1 ? "" : "s"}`);
  return lines.length ? lines.join("\n") : "(board has only freehand strokes or unlabeled lines)";
}
