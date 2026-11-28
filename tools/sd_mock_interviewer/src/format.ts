export type Span = { text: string; bold: boolean };
export type Block = { kind: "p"; spans: Span[] } | { kind: "ul"; items: Span[][] };

function spans(line: string): Span[] {
  const out: Span[] = [];
  const parts = line.split("**");
  parts.forEach((text, i) => {
    if (text) out.push({ text, bold: i % 2 === 1 && i < parts.length - 1 });
  });
  return out;
}

/** A tiny, safe Markdown subset: paragraphs, "-"/"*" lists, **bold**, headings shown as bold. */
export function parseMarkdown(src: string): Block[] {
  const blocks: Block[] = [];
  let para: string[] = [];
  let list: Span[][] | null = null;
  const flushPara = () => {
    if (para.length) blocks.push({ kind: "p", spans: spans(para.join(" ")) });
    para = [];
  };
  const flushList = () => {
    if (list) blocks.push({ kind: "ul", items: list });
    list = null;
  };
  for (const raw of src.split("\n")) {
    const line = raw.trim();
    const item = /^[-*•]\s+(.*)$/.exec(line);
    const heading = /^#{1,6}\s+(.*)$/.exec(line);
    if (!line) {
      flushPara();
      flushList();
    } else if (item) {
      flushPara();
      (list ??= []).push(spans(item[1]));
    } else if (heading) {
      flushPara();
      flushList();
      blocks.push({ kind: "p", spans: [{ text: heading[1].replace(/\*\*/g, ""), bold: true }] });
    } else {
      flushList();
      para.push(line);
    }
  }
  flushPara();
  flushList();
  return blocks;
}

const COPY: Record<string, string> = {
  cancelled: "",
  not_granted: "The interviewer needs permission to use Claude. Reload the page and choose Allow when asked.",
  sampling_disabled: "Claude isn't available for this account here.",
  not_declared: "This page can't reach Claude right now. Reload to get the latest version.",
  capability_disabled: "Claude isn't available in this view. Open the page on claude.ai.",
  capability_removed: "This app version can't reach Claude. Update the Claude app or open the page in a browser.",
  rate_limited: "Hit a usage limit. Wait a bit, then send again.",
  session_expired: "You've been signed out. Sign in to claude.ai again, then send.",
  prompt_too_large: "The conversation got too long to send. Start a new interview.",
  image_rejected: "The board picture couldn't be sent. Try again; if it keeps failing, zoom out or remove images.",
  images_unavailable: "This view can't send pictures, so the interviewer only gets the text read from the board.",
  refused: "The interviewer couldn't answer that message. Try rephrasing it.",
  empty_completion: "The interviewer gave an empty reply. Send your message again.",
  upstream_error: "Connection dropped. Send again to continue.",
};

export function errorCopy(code: string): string {
  return code in COPY ? COPY[code] : COPY.upstream_error;
}

/** mm:ss for remaining time; "-m:ss" once over. */
export function formatClock(remainingMs: number): string {
  const neg = remainingMs < 0;
  const total = Math.floor(Math.abs(remainingMs) / 1000);
  const m = Math.floor(total / 60);
  const s = String(total % 60).padStart(2, "0");
  return `${neg ? "-" : ""}${m}:${s}`;
}
