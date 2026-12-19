// Packet 064, round 2 (KX-09): a wide table scrolls sideways inside its own box, so the page
// never scrolls sideways on a phone. Round 6 (PM-165 A, the one role and focus exception of the
// packet): only while the table is wider than the box is the box a region with a name and a Tab
// stop, so a keyboard user can scroll it (WCAG 1.4.10, 2.1.1). When the table fits, the box is a
// plain div, and the page has the roles and the Tab order of main. The name is "<screen> table":
// the screen section is already a region named by its heading.
import { type ReactNode, useLayoutEffect, useRef, useState } from "react";

export function TableScroll({ label, children }: { label: string; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const overflows = useOverflow(box);
  const scrollable = overflows ? { role: "region", "aria-label": label, tabIndex: 0 } : {};
  return (
    <div ref={box} className="table-scroll" {...scrollable}>
      {children}
    </div>
  );
}

// True while the content of the box is wider than the box. It checks on mount, and again when the
// box or the table changes size.
function useOverflow(box: { current: HTMLDivElement | null }): boolean {
  const [overflows, setOverflows] = useState(false);
  useLayoutEffect(() => {
    const element = box.current;
    if (element === null) {
      return undefined;
    }
    const check = () => setOverflows(element.scrollWidth > element.clientWidth);
    check();
    if (typeof ResizeObserver === "undefined") {
      return undefined;
    }
    const observer = new ResizeObserver(check);
    observer.observe(element);
    if (element.firstElementChild !== null) {
      observer.observe(element.firstElementChild);
    }
    return () => observer.disconnect();
  }, [box]);
  return overflows;
}
