// Packet 029 round 2 (finding 2, David, PM-108 A): a same-origin session-end signal between the
// tabs of this browser, over BroadcastChannel (a browser API, no server change). A tab that
// confirms a session end posts it: a 4001 close, a 401 or 403 from /me, a sign-out or an account
// change. The signal carries no user data. A receiver never trusts the message content: any
// message only starts the purge and the /me read. Without BroadcastChannel, nothing is sent and
// nothing is received, and a tab learns of the end at its next focus or visibility change.
// Round 7 (DEC-48): the fresh-document signal of round 3 (PM-109 A) is gone. The server answers
// a read of another session with 401 session_changed, so a tab never gets the data of another
// account, and a new tab no longer makes its siblings mount again.

export const SESSION_CHANNEL = "pm-session";
export const SESSION_END = "session-end";

export interface SessionSignal {
  post: () => void;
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
    post: () => channel.postMessage(SESSION_END),
    close: () => channel.close(),
  };
}
