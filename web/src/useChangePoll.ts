// Packet 117 (spec 065 section g): while a CF-10 change of a shown field is active, the screen
// reads again on a timer, so "Applying the change" clears and the controls come back without a
// reload. A failed change writes no live event, so the live hub cannot end the wait alone.
//
// The delays rise from 3 s to 12 s. The timer stops when no change is active, while the page is
// hidden, and at unmount. Each read waits for the one before it, so reads never overlap. Polling
// only: no live subscription for field changes.
import { useEffect, useLayoutEffect, useRef, useState } from "react";

export const POLL_DELAYS_MS: readonly number[] = [3000, 4000, 5000, 8000, 12000];

function pageVisible(): boolean {
  return document.visibilityState !== "hidden";
}

function usePageVisible(): boolean {
  const [visible, setVisible] = useState(pageVisible);
  useEffect(() => {
    const changed = () => setVisible(pageVisible());
    document.addEventListener("visibilitychange", changed);
    return () => document.removeEventListener("visibilitychange", changed);
  }, []);
  return visible;
}

// `refetch` reads the screen data again in the background. A new value each render is fine.
export function useChangePoll(active: boolean, refetch: () => Promise<void>): void {
  const current = useRef(refetch);
  useLayoutEffect(() => {
    current.current = refetch;
  });
  const visible = usePageVisible();
  useEffect(() => {
    if (!active || !visible) {
      return undefined;
    }
    let stopped = false;
    let step = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const schedule = () => {
      timer = setTimeout(() => {
        step = Math.min(step + 1, POLL_DELAYS_MS.length - 1);
        // A failed read waits for the next delay. The catch keeps it from an unhandled rejection.
        void current
          .current()
          .catch(() => undefined)
          .finally(() => {
            if (!stopped) {
              schedule();
            }
          });
      }, POLL_DELAYS_MS[step]);
    };
    schedule();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [active, visible]);
}
