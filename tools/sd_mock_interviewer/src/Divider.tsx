import { useRef } from "react";
import { clampSplit } from "./split";

type Props = { boardFraction: number; onChange: (fraction: number) => void; containerRef: React.RefObject<HTMLDivElement | null> };

export function Divider({ boardFraction, onChange, containerRef }: Props) {
  const dragging = useRef(false);
  const update = (clientX: number) => {
    const box = containerRef.current?.getBoundingClientRect();
    if (box) onChange(clampSplit(clientX - box.left, box.width));
  };
  const nudge = (delta: number) => {
    const box = containerRef.current?.getBoundingClientRect();
    if (box) onChange(clampSplit((1 - boardFraction - delta) * box.width, box.width));
  };
  return (
    <div
      className="divider"
      role="separator"
      aria-orientation="vertical"
      aria-label="Resize chat and whiteboard"
      aria-valuenow={Math.round(boardFraction * 100)}
      aria-valuemin={0}
      aria-valuemax={100}
      tabIndex={0}
      onPointerDown={(e) => {
        dragging.current = true;
        e.currentTarget.setPointerCapture(e.pointerId);
        document.body.classList.add("resizing");
      }}
      onPointerMove={(e) => dragging.current && update(e.clientX)}
      onPointerUp={(e) => {
        dragging.current = false;
        e.currentTarget.releasePointerCapture(e.pointerId);
        document.body.classList.remove("resizing");
      }}
      onLostPointerCapture={() => {
        dragging.current = false;
        document.body.classList.remove("resizing");
      }}
      onKeyDown={(e) => {
        if (e.key === "ArrowLeft") nudge(0.02);
        else if (e.key === "ArrowRight") nudge(-0.02);
        else return;
        e.preventDefault();
      }}
    >
      <span className="grip" aria-hidden="true" />
    </div>
  );
}
