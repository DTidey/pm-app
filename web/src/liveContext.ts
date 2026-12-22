// Packet 029: the live client of the signed-in session, for the screens. The app owns it.
import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import { LiveClient, type SocketFactory } from "./live";
import { onSessionFreeze } from "./sessionFreeze";

export const LiveContext = createContext<LiveClient | null>(null);

export function useLiveClient(): LiveClient | null {
  return useContext(LiveContext);
}

export interface LiveSession {
  // A new key closes the old client and opens a new one: another user, epoch or CSRF token.
  key: string;
  csrfToken: string;
}

export interface LiveSignals {
  ended: () => void;
  check: () => Promise<void> | void;
}

// Packet 029 (spec 025 section a): one connection for each signed-in tab, for the whole session.
// `session` is null while no session is confirmed, and then no client exists.
export function useLiveSession(
  session: LiveSession | null,
  signals: LiveSignals,
  socket?: SocketFactory,
): LiveClient | null {
  const [client, setClient] = useState<LiveClient | null>(null);
  const latest = useRef(signals);
  useLayoutEffect(() => {
    latest.current = signals;
  });
  const key = session?.key ?? null;
  const csrfToken = session?.csrfToken ?? "";
  useEffect(() => {
    if (key === null) {
      return undefined;
    }
    const next = new LiveClient({
      csrfToken,
      onSessionEnded: () => latest.current.ended(),
      onCheckSession: () => latest.current.check(),
      socket,
    });
    next.start();
    setClient(next);
    // Packet 073 round 2 (AC-29 rule 7): a session end stops the client at once, with no render.
    const offFreeze = onSessionFreeze(() => next.halt());
    return () => {
      offFreeze();
      next.dispose();
      setClient((current) => (current === next ? null : current));
    };
  }, [key, csrfToken, socket]);
  return key === null ? null : client;
}
