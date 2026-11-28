import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Excalidraw, exportToBlob } from "@excalidraw/excalidraw";
import type { ExcalidrawImperativeAPI } from "@excalidraw/excalidraw/types";
import { ChatPanel } from "./ChatPanel";
import { Divider } from "./Divider";
import { DEFAULT_BOARD_FRACTION } from "./split";
import { boardForStorage, loadJSON, saveJSON } from "./storage";
import { KEYS, useInterviewer, type BoardSnapshot } from "./useInterviewer";
import { useTimer } from "./useTimer";

const SPLIT_KEY = "sdmi.split";
type Stored = { id: string; type: string; isDeleted?: boolean; fileId?: string | null };

function useDarkMode() {
  const get = () => {
    const attr = document.documentElement.getAttribute("data-theme");
    if (attr === "dark" || attr === "light") return attr === "dark";
    return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
  };
  const [dark, setDark] = useState(get);
  useEffect(() => {
    const mq = window.matchMedia?.("(prefers-color-scheme: dark)");
    const on = () => setDark(get());
    mq?.addEventListener("change", on);
    const obs = new MutationObserver(on);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => {
      mq?.removeEventListener("change", on);
      obs.disconnect();
    };
  }, []);
  return dark;
}

export function App() {
  const [api, setApi] = useState<ExcalidrawImperativeAPI | null>(null);
  const [boardFraction, setBoardFraction] = useState(() => {
    const f = loadJSON<number>(SPLIT_KEY, DEFAULT_BOARD_FRACTION);
    return typeof f === "number" && f > 0.2 && f < 0.95 ? f : DEFAULT_BOARD_FRACTION;
  });
  const rowRef = useRef<HTMLDivElement>(null);
  const saveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pending = useRef<{ elements: readonly Stored[]; files: Record<string, unknown> } | null>(null);
  const [boardKey, setBoardKey] = useState(0);
  const [boardNotice, setBoardNotice] = useState<string | null>(null);
  const dark = useDarkMode();

  const initialData = useMemo(() => {
    const saved = loadJSON<{ elements?: unknown[]; files?: Record<string, unknown> } | null>(KEYS.board, null);
    if (!saved || !Array.isArray(saved.elements)) return null;
    const files = saved.files ?? loadJSON<Record<string, unknown>>(KEYS.files, {});
    return { elements: saved.elements, files, scrollToContent: true };
  }, [boardKey]);

  const flush = useCallback(() => {
    if (saveTimer.current) clearTimeout(saveTimer.current);
    saveTimer.current = null;
    const p = pending.current;
    if (!p) return;
    pending.current = null;
    const { elements, files } = boardForStorage(p.elements, p.files);
    const okElements = saveJSON(KEYS.board, { elements });
    const okFiles = saveJSON(KEYS.files, files);
    setBoardNotice(
      okElements && okFiles
        ? null
        : okElements
          ? "Images on the board are too big to save in this browser. They won't survive a reload."
          : "The board is too big to save in this browser, so it won't survive a reload.",
    );
  }, []);

  useEffect(() => {
    window.addEventListener("pagehide", flush);
    return () => window.removeEventListener("pagehide", flush);
  }, [flush]);

  const getBoard = useCallback((): BoardSnapshot | null => {
    if (!api) return null;
    const elements = api.getSceneElements();
    return {
      elements,
      image: async () => {
        if (elements.length === 0) return null;
        return exportToBlob({
          elements,
          appState: { ...api.getAppState(), exportBackground: true, viewBackgroundColor: "#ffffff", exportWithDarkMode: false },
          files: api.getFiles(),
          mimeType: "image/png",
          maxWidthOrHeight: 1600,
          exportPadding: 24,
        });
      },
    };
  }, [api]);

  const timer = useTimer();
  const iv = useInterviewer(getBoard, timer.note);

  const setSplit = (f: number) => {
    setBoardFraction(f);
    saveJSON(SPLIT_KEY, f);
  };

  const reset = () => {
    iv.reset();
    timer.reset();
    if (saveTimer.current) clearTimeout(saveTimer.current);
    pending.current = null;
    setBoardNotice(null);
    setBoardKey((k) => k + 1); // remount: also drops Excalidraw's in-memory image files
  };

  return (
    <div className="app" ref={rowRef}>
      <div className="chat-pane" style={{ width: `${(1 - boardFraction) * 100}%` }}>
        <ChatPanel
          messages={iv.messages}
          streaming={iv.streaming}
          status={iv.status}
          notice={iv.notice ?? boardNotice}
          timer={timer}
          onSend={iv.send}
          onGrade={iv.grade}
          onStop={iv.stop}
          onReset={reset}
        />
      </div>
      <Divider boardFraction={boardFraction} onChange={setSplit} containerRef={rowRef} />
      <div className="board-pane">
        <Excalidraw
          key={boardKey}
          excalidrawAPI={setApi}
          initialData={initialData as never}
          theme={dark ? "dark" : "light"}
          UIOptions={{ canvasActions: { loadScene: false, saveToActiveFile: false, export: false } }}
          onChange={(elements, _appState, files) => {
            pending.current = { elements, files };
            if (saveTimer.current) clearTimeout(saveTimer.current);
            saveTimer.current = setTimeout(flush, 800);
          }}
        />
      </div>
    </div>
  );
}
