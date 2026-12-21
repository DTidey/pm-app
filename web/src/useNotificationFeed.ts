// Packet 032 (RT-04, NT-03, AC-27 rule 13, spec 025 section f): live notifications and the polling
// fallback. The App mounts one `NotificationFeed` for the signed-in session, under the live
// context. It subscribes to `user:{id}` through `useLiveClient()` and calls `onReload` for each
// reload. The unread count and an open inbox then read their data again. Frames hold no data
// (DEC-29.1).
//
// - `notifications.changed` opens a 300 ms window (DEC-31.4) that starts at the first frame and
//   does not restart. One reload runs when it ends.
// - After each `subscribed`, also after a reconnect, one reload runs at once (RT-07, AT-64).
// - `view.refetch` closes the window and reloads at once (AC-29 rule 2).
// - Polling (round 2): only while the live connection is not open, the inbox indicator shows and
//   the page is not hidden. A poll runs at most every 60 seconds (DEC-45.7), counted from the
//   last reload of any kind. A return to a visible tab, or a drop of the connection, reloads at
//   once only when 60 seconds or more passed since the last reload.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

import type { LiveClient, LiveFrame } from "./live";
import { useLiveClient } from "./liveContext";
import { sessionFrozen } from "./sessionFreeze";
import { REFETCH_DEBOUNCE_MS } from "./useLiveBoard";

export const POLL_INTERVAL_MS = 60_000;
// Round 5: a poll that the fire-time check skipped checks again after this wait.
const SKIP_RETRY_MS = 1_000;

interface FeedProps {
  // The signed-in user while the inbox indicator is rendered, else null. Null subscribes to
  // nothing and polls nothing.
  userId: string | null;
  // True while the inbox indicator shows (not hidden for a resume). Polling needs it (NT-03).
  indicatorShown: boolean;
  // `guard` (round 5): only a poll has one. The count and the inbox call it when their requests
  // start, and send nothing when it is false.
  onReload: (guard?: () => boolean) => void;
  // The user subscription closed for access (AC-29).
  onAccessLost: () => void;
}

// The feed takes the shared live client of the session from the live context.
export function NotificationFeed(props: FeedProps): null {
  useNotificationFeed(useLiveClient(), props);
  return null;
}

export function useNotificationFeed(client: LiveClient | null, props: FeedProps): void {
  const latest = useRef(props);
  useLayoutEffect(() => {
    latest.current = props;
  });
  // The time of the last reload of any kind. It survives every visibility and connection change.
  const lastReload = useRef(Date.now());
  const reload = useCallback((guard?: () => boolean) => {
    lastReload.current = Date.now();
    latest.current.onReload(guard);
  }, []);
  const accessLost = useCallback(() => latest.current.onAccessLost(), []);
  useInboxSubscription(client, props.userId, reload, accessLost);
  const open = useConnectionOpen(client);
  // Round 4 (finding 5): the timer checks the connection and the tab again when it fires.
  const allowed = useCallback(() => client?.state !== "open" && document.visibilityState !== "hidden", [client]);
  const poll = useCallback(() => reload(allowed), [reload, allowed]);
  usePolling(props.userId !== null && props.indicatorShown && !open, poll, lastReload, allowed);
}

// Spec 025 section f, packet 029 Follow-up: the client state `open` or not is the polling input.
function useConnectionOpen(client: LiveClient | null): boolean {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (client === null) {
      return undefined;
    }
    setOpen(client.state === "open");
    const off = client.onChange(() => setOpen(client.state === "open"));
    return () => {
      off();
      setOpen(false);
    };
  }, [client]);
  return client !== null && open;
}

function useInboxSubscription(
  client: LiveClient | null,
  userId: string | null,
  reload: () => void,
  accessLost: () => void,
): void {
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
      // error code (for example `limit`) is no access loss. Spec 025 has no fallback for it.
      closed: (kind, code) => {
        clear();
        if (kind === "access" || code === "not_found") {
          accessLost();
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
    return () => {
      clear();
      inbox.close();
    };
  }, [client, userId, reload, accessLost]);
}

// NT-03, RT-04: while `active` and the page is not hidden, reload at most every 60 seconds,
// counted from `lastReload`. A restart never brings a poll forward and never postpones it past
// 60 seconds after the last reload.
function usePolling(
  active: boolean,
  reload: () => void,
  lastReload: { readonly current: number },
  allowed: () => boolean,
): void {
  const [visible, setVisible] = useState(() => document.visibilityState !== "hidden");
  useEffect(() => {
    const changed = () => setVisible(document.visibilityState !== "hidden");
    document.addEventListener("visibilitychange", changed);
    return () => document.removeEventListener("visibilitychange", changed);
  }, []);
  useEffect(() => {
    if (!active || !visible) {
      return undefined;
    }
    let timer: ReturnType<typeof setTimeout>;
    const fire = () => {
      // Round 4: the connection can have opened, or the tab hidden, before React ran the effect
      // again. Then send nothing. Round 5: check again soon, so polling goes on when the state
      // changes back before React hears of it. A state change that React hears restarts this effect.
      // Packet 073 round 2 (AC-29 rule 7): no poll of an ended session while its screens are frozen.
      if (!allowed() || sessionFrozen()) {
        timer = setTimeout(fire, SKIP_RETRY_MS);
        return;
      }
      // A live reload can have run in the wait: count from it.
      if (Date.now() - lastReload.current >= POLL_INTERVAL_MS) {
        reload();
      }
      next();
    };
    const next = () => {
      timer = setTimeout(fire, Math.max(0, lastReload.current + POLL_INTERVAL_MS - Date.now()));
    };
    next();
    return () => clearTimeout(timer);
  }, [active, visible, reload, lastReload, allowed]);
}
