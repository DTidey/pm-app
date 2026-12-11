// Packet 031: the unread count indicator of the user bar (NT-01, NT-03, AC-21). No live part and
// no polling: the count loads when the indicator mounts and again when `refresh` changes (the
// inbox opens, Mark read, Mark all read). The request is background (SES-01 item 4). The App
// keys it by session, so an account switch drops the count (DEC-29.5, AC-29).
import { useEffect, useLayoutEffect, useRef, useState } from "react";

import { Link } from "./Link";
import { getUnreadCount } from "./notificationsApi";
import { INBOX_PATH, type Navigate } from "./route";

interface InboxLinkProps {
  refresh: number;
  navigate: Navigate;
  onSignedOut: () => void;
  // Round 5 (PM-51 B): a count 403 goes to the shell denial, as every inbox 403 does.
  onAccessLost?: () => void;
}

export function inboxLabel(unread: number | null): string {
  return unread === null || unread === 0 ? "Inbox" : `Inbox (${unread} unread)`;
}

export function InboxLink({ refresh, navigate, onSignedOut, onAccessLost }: InboxLinkProps) {
  const [unread, setUnread] = useState<number | null>(null);
  const requests = useRef(0);
  const signedOut = useRef(onSignedOut);
  const accessLost = useRef(onAccessLost);
  useLayoutEffect(() => {
    signedOut.current = onSignedOut;
    accessLost.current = onAccessLost;
  });

  useEffect(() => {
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
  }, [refresh]);

  return (
    <Link to={INBOX_PATH} navigate={navigate}>
      {inboxLabel(unread)}
    </Link>
  );
}
