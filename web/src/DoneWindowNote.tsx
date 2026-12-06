// Packet 013, KX-05: the exact UTC cutoff, the recent Done count and the complete Done count,
// with Show older Done.
import type { DoneScope, DoneWindow } from "./boardApi";

export function utcMinute(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : `${date.toISOString().slice(0, 16).replace("T", " ")} UTC`;
}

interface DoneWindowNoteProps {
  window: DoneWindow;
  onChange: (scope: DoneScope) => void;
}

export function DoneWindowNote({ window, onChange }: DoneWindowNoteProps) {
  if (window.scope === "all") {
    return (
      <div className="done-window">
        <p>All {window.all_total} Done tasks.</p>
        <button type="button" onClick={() => onChange("recent")}>
          Show recent Done
        </button>
      </div>
    );
  }
  return (
    <div className="done-window">
      <p>
        Entered Done since {utcMinute(window.cutoff)}: {window.recent_total} of{" "}
        {window.all_total} Done tasks.
      </p>
      <button type="button" onClick={() => onChange("all")}>
        Show older Done
      </button>
    </div>
  );
}
