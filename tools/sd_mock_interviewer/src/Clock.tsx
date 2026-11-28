import { useRef, useState } from "react";
import { formatClock } from "./format";
import { parseDuration } from "./timer";

type Props = {
  left: number;
  running: boolean;
  onToggle: () => void;
  onSet: (ms: number) => void;
  onReset: () => void;
};

const PlayIcon = () => (
  <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><path d="M4 2.5v11l9-5.5z" fill="currentColor" /></svg>
);
const PauseIcon = () => (
  <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
    <rect x="3.5" y="2.5" width="3" height="11" rx="0.5" fill="currentColor" />
    <rect x="9.5" y="2.5" width="3" height="11" rx="0.5" fill="currentColor" />
  </svg>
);
const ResetIcon = () => (
  <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
    <path d="M2.8 8a5.2 5.2 0 1 0 1.6-3.8" />
    <path d="M2.5 2v3.2h3.2" />
  </svg>
);

/** Countdown the user drives: click the time to type a new one, play/pause, reset. */
export function Clock({ left, running, onToggle, onSet, onReset }: Props) {
  const [draft, setDraft] = useState<string | null>(null);
  const [invalid, setInvalid] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const editing = useRef(false); // guards against a blur firing after Enter/Escape already closed the field
  const cls = left < 0 ? "clock over" : left < 5 * 60_000 ? "clock low" : "clock";

  const startEdit = () => {
    editing.current = true;
    setDraft(formatClock(Math.max(0, left)));
    setInvalid(false);
    requestAnimationFrame(() => inputRef.current?.select());
  };
  const apply = (keepEditingIfInvalid: boolean) => {
    if (draft == null || !editing.current) return;
    const ms = parseDuration(draft);
    if (ms == null && keepEditingIfInvalid) {
      setInvalid(true);
      return;
    }
    if (ms != null) onSet(ms);
    editing.current = false;
    setDraft(null);
  };

  return (
    <div className="timer" role="group" aria-label="Interview timer">
      {draft == null ? (
        <button type="button" className={`${cls} time`} onClick={startEdit} title="Click to set the time (e.g. 30 or 45:00)">
          {formatClock(left)}
        </button>
      ) : (
        <input
          ref={inputRef}
          className={invalid ? "clock time-edit invalid" : "clock time-edit"}
          aria-label="Time left, in minutes or m:ss"
          aria-invalid={invalid}
          value={draft}
          autoFocus
          onChange={(e) => {
            setDraft(e.target.value);
            setInvalid(false);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              apply(true);
            } else if (e.key === "Escape") {
              e.preventDefault();
              editing.current = false;
              setDraft(null);
            }
          }}
          onBlur={() => apply(false)}
        />
      )}
      <button type="button" className="icon" onClick={onToggle} aria-label={running ? "Pause timer" : "Start timer"} title={running ? "Pause" : "Start"}>
        {running ? <PauseIcon /> : <PlayIcon />}
      </button>
      <button type="button" className="icon" onClick={onReset} aria-label="Reset timer" title="Reset timer">
        <ResetIcon />
      </button>
    </div>
  );
}
