// Packet 047 (KX-09): true on a narrow viewport, where the board shows one column at a time.
// The query is the only board breakpoint: styles.css follows the `board-narrow` class. Below
// 60rem, four 14rem columns, their gaps and the page padding do not fit side by side. 200% zoom
// on a 1280 px screen is also narrow.
import { useSyncExternalStore } from "react";

export const NARROW_QUERY = "(max-width: 60rem)";

// A browser without matchMedia (and jsdom) gets the wide board.
function media(): MediaQueryList | null {
  return typeof window.matchMedia === "function" ? window.matchMedia(NARROW_QUERY) : null;
}

function subscribe(onChange: () => void): () => void {
  const list = media();
  list?.addEventListener("change", onChange);
  return () => list?.removeEventListener("change", onChange);
}

function narrowNow(): boolean {
  return media()?.matches ?? false;
}

export function useNarrowView(): boolean {
  return useSyncExternalStore(subscribe, narrowNow);
}
