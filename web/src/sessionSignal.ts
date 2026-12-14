// Packet 029 round 2 (finding 2, David, PM-108 A): a same-origin session-end signal between the
// tabs of this browser, over BroadcastChannel (a browser API, no server change). A tab that
// confirms a session end posts it: a 4001 close, a 401 or 403 from /me, a sign-out or an account
// change. The signal carries no user data. A receiver never trusts the message content: any
// message only starts the purge and the /me read. Without BroadcastChannel, nothing is sent and
// nothing is received, and a tab learns of the end at its next focus or visibility change.
// Round 3 (David, PM-109 A): a fresh document whose first /me confirms a user posts
// `session-changed`, so a sibling tab of another user (also one without a socket) checks /me.

export const SESSION_CHANNEL = "pm-session";
export const SESSION_END = "session-end";
export const SESSION_CHANGED = "session-changed";
export type SessionSignalKind = typeof SESSION_END | typeof SESSION_CHANGED;

export interface SessionSignal {
  post: (kind?: SessionSignalKind) => void;
  close: () => void;
}

const NO_SIGNAL: SessionSignal = { post: () => undefined, close: () => undefined };

export function openSessionSignal(onSignal: () => void): SessionSignal {
  if (typeof BroadcastChannel === "undefined") {
    return NO_SIGNAL;
  }
  const channel = new BroadcastChannel(SESSION_CHANNEL);
  // The content is not read: a malformed or crafted message also only starts the /me check.
  channel.onmessage = () => onSignal();
  channel.onmessageerror = () => onSignal();
  return {
    post: (kind = SESSION_END) => channel.postMessage(kind),
    close: () => channel.close(),
  };
}
