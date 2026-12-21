// Packet 031: the unread count indicator of the user bar (NT-01, NT-03, AC-21). The count loads
// when the indicator mounts and again when `refresh` changes (the inbox opens, Mark read, Mark all
// read). Packet 032: also when `liveRefresh` changes (a live event, a reconnect or a poll of the
// notification feed). The request is background (SES-01 item 4). The App keys it by session, so
// an account switch drops the count (DEC-29.5, AC-29).
// Packet 064, round 6 (AC16): the count reader and the link are two components. The reader stays
// mounted in one place of App, so a change of layout starts no request and keeps the count. The
// link renders the count in the main navigation or in the narrow top bar.
import { useEffect, useLayoutEffect, useRef } from "react";

import { Link } from "./Link";
import { getUnreadCount } from "./notificationsApi";
import { INBOX_PATH, type Navigate } from "./route";
import type { OnSignedOut } from "./api";

interface UnreadCountReaderProps {
  refresh: number;
  liveRefresh?: number;
  // Round 5: false when a poll must not start its request now.
  liveStart?: () => boolean;
  onSignedOut: OnSignedOut;
  // Round 5 (PM-51 B): a count 403 goes to the shell denial, as every inbox 403 does.
  onAccessLost?: () => void;
  // The count, or null for the plain label. Round 7: App keeps the count with the key of the
  // session and role that read it, so a new session never shows the count of the old one.
  onCount: (unread: number | null) => void;
}

export function inboxLabel(unread: number | null): string {
  return unread === null || unread === 0 ? "Inbox" : `Inbox (${unread} unread)`;
}

export function InboxLink({ unread, navigate }: { unread: number | null; navigate: Navigate }) {
  return (
    <Link to={INBOX_PATH} navigate={navigate}>
      {inboxLabel(unread)}
    </Link>
  );
}

export function UnreadCountReader(props: UnreadCountReaderProps) {
  const { refresh, liveRefresh = 0, liveStart, onSignedOut, onAccessLost, onCount } = props;
  const count = useRef(onCount);
  useLayoutEffect(() => {
    count.current = onCount;
  });
  const requests = useRef(0);
  const signedOut = useRef(onSignedOut);
  const accessLost = useRef(onAccessLost);
  useLayoutEffect(() => {
    signedOut.current = onSignedOut;
    accessLost.current = onAccessLost;
  });

  const mayStart = useRef(liveStart);
  useLayoutEffect(() => {
    mayStart.current = liveStart;
  });
  const seen = useRef({ refresh, liveRefresh });
  useEffect(() => {
    // Round 5: a change of the feed signal alone is a feed reload. A poll checks its guard when
    // the request starts: the connection can be open or the tab hidden by now.
    const fromFeed = seen.current.refresh === refresh && seen.current.liveRefresh !== liveRefresh;
    seen.current = { refresh, liveRefresh };
    if (fromFeed && mayStart.current?.() === false) {
      return undefined;
    }
    let active = true;
    const request = ++requests.current;
    void getUnreadCount().then((answer) => {
      if (answer.kind === "signed-out") {
        signedOut.current(answer.reason);
      }
      if (answer.kind === "forbidden" && active) {
        accessLost.current?.();
        return;
      }
      // The newest read wins. A failed read shows the plain label.
      if (!active || request !== requests.current) {
        return;
      }
      count.current(answer.kind === "ok" ? answer.data.unread : null);
    });
    return () => {
      active = false;
    };
  }, [refresh, liveRefresh]);

  return null;
}
