import { useEffect, useRef, useState } from "react";
import { parseMarkdown, formatClock, type Span } from "./format";
import type { ChatMessage, Status } from "./useInterviewer";

const INTERVIEW_MS = 45 * 60 * 1000;

function Spans({ spans }: { spans: Span[] }) {
  return <>{spans.map((s, i) => (s.bold ? <strong key={i}>{s.text}</strong> : <span key={i}>{s.text}</span>))}</>;
}

function Rich({ text }: { text: string }) {
  return (
    <>
      {parseMarkdown(text).map((b, i) =>
        b.kind === "p" ? (
          <p key={i}><Spans spans={b.spans} /></p>
        ) : (
          <ul key={i}>{b.items.map((it, j) => <li key={j}><Spans spans={it} /></li>)}</ul>
        ),
      )}
    </>
  );
}

function Clock({ started }: { started: number | null }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (started == null) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [started]);
  const remaining = started == null ? INTERVIEW_MS : INTERVIEW_MS - (now - started);
  const cls = remaining < 0 ? "clock over" : remaining < 5 * 60 * 1000 ? "clock low" : "clock";
  return (
    <span className={cls} title={started == null ? "Starts with your first message" : "Time left in the 45-minute interview"}>
      {formatClock(remaining)}
    </span>
  );
}

type Props = {
  messages: ChatMessage[];
  streaming: string | null;
  status: Status;
  notice: string | null;
  started: number | null;
  onSend: (text: string) => void;
  onGrade: () => void;
  onStop: () => void;
  onReset: () => void;
};

export function ChatPanel(p: Props) {
  const [draft, setDraft] = useState("");
  const [confirmReset, setConfirmReset] = useState(false);
  const logRef = useRef<HTMLDivElement>(null);
  const busy = p.status === "thinking";
  const canTalk = p.status === "ready";
  const graded = p.messages.some((m) => m.kind === "scorecard");

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [p.messages, p.streaming]);

  useEffect(() => {
    if (!confirmReset) return;
    const t = setTimeout(() => setConfirmReset(false), 4000);
    return () => clearTimeout(t);
  }, [confirmReset]);

  const submit = () => {
    if (!canTalk || !draft.trim()) return;
    p.onSend(draft);
    setDraft("");
  };

  return (
    <section className="chat" aria-label="Interviewer chat">
      <header className="chat-head">
        <div className="who">
          <span className={`dot ${p.status}`} aria-hidden="true" />
          <h1>Interviewer</h1>
        </div>
        <Clock started={p.started} />
        <button
          type="button"
          className={confirmReset ? "ghost danger" : "ghost"}
          onClick={() => {
            if (confirmReset) {
              setConfirmReset(false);
              p.onReset();
            } else setConfirmReset(true);
          }}
        >
          {confirmReset ? "Clear board & chat?" : "New interview"}
        </button>
      </header>

      <div className="log" ref={logRef} aria-live="polite">
        {p.messages.map((m, i) => (
          <div key={i} className={`msg ${m.role} ${m.kind ?? ""}`}>
            {m.role === "assistant" ? <Rich text={m.content} /> : <p>{m.content}</p>}
          </div>
        ))}
        {p.streaming != null && (
          <div className="msg assistant pending">
            {p.streaming ? <Rich text={p.streaming} /> : <p className="thinking">Looking at your board…</p>}
          </div>
        )}
      </div>

      {p.notice && <p className="notice" role="status">{p.notice}</p>}

      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <label htmlFor="msg" className="sr-only">Message to the interviewer</label>
        <textarea
          id="msg"
          rows={3}
          value={draft}
          placeholder={canTalk || busy ? "Talk through your design… (Enter to send, Shift+Enter for a new line)" : "The interviewer isn't connected"}
          disabled={!canTalk && !busy}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              submit();
            }
          }}
        />
        <div className="actions">
          <button type="button" className="ghost" onClick={p.onGrade} disabled={!canTalk || p.messages.length < 3 || graded}>
            End &amp; grade
          </button>
          {busy ? (
            <button type="button" className="primary" onClick={p.onStop}>Stop</button>
          ) : (
            <button type="submit" className="primary" disabled={!canTalk || !draft.trim()}>Send</button>
          )}
        </div>
      </form>
    </section>
  );
}
