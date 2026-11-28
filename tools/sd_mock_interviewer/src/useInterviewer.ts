import { useCallback, useEffect, useRef, useState } from "react";
import type { SampleFn } from "./claude";
import { buildTurns, boardMessage, GRADE_REQUEST, type Turn } from "./interview";
import { summarizeBoard, type ExcalidrawElementLike } from "./boardSummary";
import { errorCopy } from "./format";
import { loadJSON, saveJSON, removeKeys } from "./storage";

/** A chat line. `sent` is what the interviewer actually received (with the board text); `content` is what we show. */
export type ChatMessage = Turn & { sent?: string; kind?: "grade-request" | "scorecard" };

export const GREETING: ChatMessage = {
  role: "assistant",
  content: 'Hi, I\'ll be your interviewer today. Which system would you like to design? Say "surprise me" and I\'ll pick one.',
};

export const KEYS = { chat: "sdmi.chat", started: "sdmi.started", board: "sdmi.board" };

export type BoardSnapshot = { elements: readonly ExcalidrawElementLike[]; image: () => Promise<Blob | null> };
export type Status = "connecting" | "ready" | "thinking" | "unavailable";

export function useInterviewer(getBoard: () => BoardSnapshot | null) {
  const [messages, setMessages] = useState<ChatMessage[]>(() => loadJSON(KEYS.chat, [GREETING]));
  const [started, setStarted] = useState<number | null>(() => loadJSON<number | null>(KEYS.started, null));
  const [streaming, setStreaming] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("connecting");
  const [notice, setNotice] = useState<string | null>(null);
  const sampleRef = useRef<SampleFn | null>(null);
  const imagesOk = useRef(false);
  const ctlRef = useRef<AbortController | null>(null);

  useEffect(() => {
    let alive = true;
    const runtime = window.claude;
    if (!runtime) {
      setStatus("unavailable");
      setNotice("The interviewer only works when this page is open on claude.ai. You can still draw.");
      return;
    }
    runtime.use("sample").then(async (sample) => {
      if (!alive) return;
      if (!sample) {
        setStatus("unavailable");
        setNotice("Claude isn't available in this view. Open the page on claude.ai to talk to the interviewer.");
        return;
      }
      sampleRef.current = sample;
      const limits = await sample.limits().catch(() => null);
      imagesOk.current = !!limits?.images;
      if (alive) setStatus("ready");
    });
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => saveJSON(KEYS.chat, messages), [messages]);

  const ask = useCallback(
    async (shown: ChatMessage, userText: string, opts: { grading?: boolean } = {}) => {
      const sample = sampleRef.current;
      if (!sample || status === "thinking") return;
      const board = getBoard();
      const elements = board?.elements ?? [];
      const summary = summarizeBoard(elements);
      const now = Date.now();
      const start = started ?? now;
      if (started == null) {
        setStarted(now);
        saveJSON(KEYS.started, now);
      }
      const elapsed = Math.round((now - start) / 60000);
      const history: Turn[] = messages.map((m) => ({ role: m.role, content: m.sent ?? m.content }));
      const turns = buildTurns(history, userText, summary, elapsed);
      const userMsg: ChatMessage = { ...shown, sent: boardMessage(userText, summary, elapsed) };
      setMessages((prev) => [...prev, userMsg]);
      setStatus("thinking");
      setNotice(null);
      setStreaming("");

      let image: Blob | null = null;
      if (imagesOk.current && board) {
        image = await board.image().catch(() => null);
      }
      const ctl = new AbortController();
      ctlRef.current = ctl;
      try {
        const { text, truncated } = await sample(turns, {
          cache: false,
          signal: ctl.signal,
          modelTier: opts.grading ? "complex" : "default",
          ...(image ? { images: [image] } : {}),
          onText: ({ text }: { text: string }) => setStreaming(text),
        });
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: text, kind: opts.grading ? "scorecard" : undefined },
        ]);
        if (truncated) setNotice("That reply was cut short.");
        if (!imagesOk.current && elements.length > 0) {
          setNotice("This view can't send pictures, so the interviewer only gets the text read from the board.");
        }
      } catch (e) {
        const err = e as { code?: string; text?: string };
        const partial = err.code === "refused" ? "" : err.text ?? "";
        if (partial.trim()) setMessages((prev) => [...prev, { role: "assistant", content: partial }]);
        const copy = errorCopy(err.code ?? "upstream_error");
        if (copy) setNotice(copy);
        if (err.code === "not_granted" || err.code === "sampling_disabled") {
          setStatus("unavailable");
          return;
        }
      } finally {
        setStreaming(null);
        ctlRef.current = null;
      }
      setStatus((s) => (s === "thinking" ? "ready" : s));
    },
    [getBoard, messages, started, status],
  );

  const send = useCallback((text: string) => {
    const t = text.trim();
    if (t) void ask({ role: "user", content: t }, t);
  }, [ask]);

  const grade = useCallback(() => {
    void ask({ role: "user", content: "I'm done. Please grade the interview.", kind: "grade-request" }, GRADE_REQUEST, {
      grading: true,
    });
  }, [ask]);

  const stop = useCallback(() => ctlRef.current?.abort(), []);

  const reset = useCallback(() => {
    ctlRef.current?.abort();
    removeKeys([KEYS.chat, KEYS.started, KEYS.board]);
    setMessages([GREETING]);
    setStarted(null);
    setNotice(null);
  }, []);

  return { messages, streaming, status, notice, started, send, grade, stop, reset };
}
