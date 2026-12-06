// Packet 013: an in-app link. A plain click changes the screen without a page load. A modified
// or middle click keeps the browser default, for example a new tab.
import type { MouseEvent, ReactNode } from "react";

import type { Navigate } from "./route";

interface LinkProps {
  to: string;
  navigate: Navigate;
  children: ReactNode;
}

export function Link({ to, navigate, children }: LinkProps) {
  const onClick = (event: MouseEvent<HTMLAnchorElement>) => {
    const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
    if (event.defaultPrevented || event.button !== 0 || modified) {
      return;
    }
    event.preventDefault();
    navigate(to);
  };
  return (
    <a href={to} onClick={onClick}>
      {children}
    </a>
  );
}
