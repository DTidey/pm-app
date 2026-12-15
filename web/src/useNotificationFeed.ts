// Packet 032 (RT-04, NT-03, AC-27 rule 13, spec 025 section f): live notifications and the polling
// fallback. The App runs one feed for the signed-in session. It subscribes to `user:{id}` through
// the live client of packet 029 and returns a reload signal: each reload adds 1. The unread count
// and an open inbox read their data again when the signal changes. Frames hold no data (DEC-29.1).
//
// - `notifications.changed` opens a 300 ms window (DEC-31.4) that starts at the first frame and
//   does not restart. One reload runs when it ends.
// - After each `subscribed`, also after a reconnect, one reload runs at once (RT-07, AT-64).
// - While the feed is not live and the page is not hidden, a reload runs every 60 seconds
//   (DEC-45.7). A hidden page polls nothing. When it shows again, one reload runs at once.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

import type { LiveClient, LiveFrame } from "./live";
import { REFETCH_DEBOUNCE_MS } from "./useLiveBoard";

export const POLL_INTERVAL_MS = 60_000;

// `userId`: the signed-in user while the user bar shows the inbox indicator, else null. Null
// subscribes to nothing and polls nothing. `onAccessLost`: the subscription closed for access.
export function useNotificationFeed(
  client: LiveClient | null,
  userId: string | null,
  onAccessLost: () => void,
): number {
  const [signal, setSignal] = useState(0);
  const reload = useCallback(() => setSignal((current) => current + 1), []);
  const accessLost = useRef(onAccessLost);
  useLayoutEffect(() => {
    accessLost.current = onAccessLost;
  });
  const live = useInboxSubscription(client, userId, reload, accessLost);
  usePolling(userId !== null && !live, reload);
  return signal;
}

// Returns true while the feed is live: the connection is open and the server confirmed the user
// subscription. An `error {code: limit}` leaves the connection open with no inbox delivery, so the
// confirmation counts too.
function useInboxSubscription(
  client: LiveClient | null,
  userId: string | null,
  reload: () => void,
  accessLost: { readonly current: () => void },
): boolean {
  const [live, setLive] = useState(false);
  useEffect(() => {
    if (client === null || userId === null) {
      return undefined;
    }
    let timer: ReturnType<typeof setTimeout> | null = null;
    const clear = () => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
    };
    const flush = () => {
      timer = null;
      reload();
    };
    const inbox = client.subscribe(`user:${userId}`, {
      frame: (frame: LiveFrame) => {
        if (frame.type === "notifications.changed") {
          timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
        }
      },
      subscribed: reload,
      // AC-29: the inbox denial of the App clears the count and the rows and reads /me. Another
      // error code (for example `limit`) is no access loss: the fallback polls.
      closed: (kind, code) => {
        clear();
        if (kind === "access" || code === "not_found") {
          accessLost.current();
        }
      },
      // AC-29 rule 2: the reload replaces the rows, so a row that it does not return goes.
      refetch: () => {
        clear();
        reload();
      },
      // A 4001 close takes the session-end path of the App.
      reset: clear,
    });
    const off = client.onChange(() => setLive(client.state === "open" && inbox.confirmed));
    return () => {
      clear();
      off();
      inbox.close();
      setLive(false);
    };
  }, [client, userId, reload, accessLost]);
  return client !== null && userId !== null && live;
}

// NT-03: poll only while `active` and the page is not hidden.
function usePolling(active: boolean, reload: () => void): void {
  const [visible, setVisible] = useState(() => document.visibilityState !== "hidden");
  const wasHidden = useRef(false);
  useEffect(() => {
    const changed = () => setVisible(document.visibilityState !== "hidden");
    document.addEventListener("visibilitychange", changed);
    return () => document.removeEventListener("visibilitychange", changed);
  }, []);
  useEffect(() => {
    if (!visible) {
      wasHidden.current = true;
      return undefined;
    }
    const returned = wasHidden.current;
    wasHidden.current = false;
    if (!active) {
      return undefined;
    }
    if (returned) {
      reload();
    }
    const timer = setInterval(reload, POLL_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [active, visible, reload]);
}
