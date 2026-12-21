// Packet 013: an in-app link. A plain click changes the screen without a page load. A modified
// or middle click keeps the browser default, for example a new tab.
import type { MouseEvent, ReactNode } from "react";

import type { Navigate, ReturnState } from "./route";

interface LinkProps {
  to: string;
  navigate: Navigate;
  children: ReactNode;
  // Packet 019: the history state of the new entry (IDs and sort keys only, DEC-29.5).
  // Packet 076: also the return state of a team board.
  state?: ReturnState;
  // Packet 064: the look of the link only.
  className?: string;
}

export function Link({ to, navigate, children, state, className }: LinkProps) {
  const onClick = (event: MouseEvent<HTMLAnchorElement>) => {
    const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
    if (event.defaultPrevented || event.button !== 0 || modified) {
      return;
    }
    event.preventDefault();
    if (state === undefined) {
      navigate(to);
    } else {
      navigate(to, state);
    }
  };
  return (
    <a href={to} className={className} onClick={onClick}>
      {children}
    </a>
  );
}
