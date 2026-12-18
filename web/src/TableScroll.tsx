// Packet 064, round 2 (KX-09): a wide table scrolls sideways inside its own box, so the page
// never scrolls sideways on a phone. The box takes the keyboard focus, so a keyboard user can
// scroll it too. Its name is "<screen> table": the screen section is already a region named by its
// heading, and two landmarks with one name are hard to tell apart.
import type { ReactNode } from "react";

export function TableScroll({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="table-scroll" role="region" aria-label={label} tabIndex={0}>
      {children}
    </div>
  );
}
