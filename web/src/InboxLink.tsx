// Packet 031: the unread count indicator of the user bar (NT-01, NT-03, AC-21). The count loads
// when the indicator mounts and again when `refresh` changes (the inbox opens, Mark read, Mark all
// read). Packet 032: also when `liveRefresh` changes (a live event, a reconnect or a poll of the
// notification feed). The request is background (SES-01 item 4). The App keys it by session, so
// an account switch drops the count (DEC-29.5, AC-29).
import { useEffect, useLayoutEffect, useRef, useState } from "react";

import { Link } from "./Link";
import { getUnreadCount } from "./notificationsApi";
import { INBOX_PATH, type Navigate } from "./route";

interface InboxLinkProps {
  refresh: number;
  liveRefresh?: number;
  // Round 5: false when a poll must not start its request now.
  liveStart?: () => boolean;
  navigate: Navigate;
  onSignedOut: () => void;
  // Round 5 (PM-51 B): a count 403 goes to the shell denial, as every inbox 403 does.
  onAccessLost?: () => void;
}

export function inboxLabel(unread: number | null): string {
  return unread === null || unread === 0 ? "Inbox" : `Inbox (${unread} unread)`;
}

export function InboxLink(props: InboxLinkProps) {
  const { refresh, liveRefresh = 0, liveStart, navigate, onSignedOut, onAccessLost } = props;
  const [unread, setUnread] = useState<number | null>(null);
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
        signedOut.current();
      }
      if (answer.kind === "forbidden" && active) {
        accessLost.current?.();
        return;
      }
      // The newest read wins. A failed read shows the plain label.
      if (!active || request !== requests.current) {
        return;
      }
      setUnread(answer.kind === "ok" ? answer.data.unread : null);
    });
    return () => {
      active = false;
    };
  }, [refresh, liveRefresh]);

  return (
    <Link to={INBOX_PATH} navigate={navigate}>
      {inboxLabel(unread)}
    </Link>
  );
}
