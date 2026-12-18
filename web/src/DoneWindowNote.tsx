// Packet 013, KX-05: the exact UTC cutoff, the recent Done count and the complete Done count,
// with Show older Done.
import { Button } from "@/components/ui/button";

import type { DoneScope, DoneWindow } from "./boardApi";

// An ISO 8601 date-time with seconds, an optional fraction and a UTC offset, as the API sends it.
const ISO_DATE_TIME = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;

// KX-05: the exact cutoff in UTC, for example "2026-11-06 09:30:15.123456 UTC". The fraction
// stays as the server sent it, because Date keeps milliseconds only. An offset changes whole
// seconds only, so Date converts the seconds part. A value that does not parse shows unchanged.
export function exactUtc(value: string): string {
  const match = ISO_DATE_TIME.exec(value);
  if (match === null) {
    return value;
  }
  const [, day, time, fraction = "", offset] = match;
  const wallClock = `${day}T${time}`;
  // A wall-clock time that does not survive a round trip, for example month 13, is not valid.
  const asUtc = new Date(`${wallClock}Z`);
  if (Number.isNaN(asUtc.getTime()) || asUtc.toISOString().slice(0, 19) !== wallClock) {
    return value;
  }
  // An offset such as +25:00 matches the pattern but gives an invalid date. Formatting it would
  // throw during render, so the server value shows unchanged.
  const converted = new Date(`${wallClock}${offset}`);
  if (Number.isNaN(converted.getTime())) {
    return value;
  }
  return `${converted.toISOString().slice(0, 19).replace("T", " ")}${fraction} UTC`;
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
        <Button variant="outline" type="button" onClick={() => onChange("recent")}>
          Show recent Done
        </Button>
      </div>
    );
  }
  return (
    <div className="done-window">
      <p>
        Entered Done since {exactUtc(window.cutoff)}: {window.recent_total} of{" "}
        {window.all_total} Done tasks.
      </p>
      <Button variant="outline" type="button" onClick={() => onChange("all")}>
        Show older Done
      </Button>
    </div>
  );
}
