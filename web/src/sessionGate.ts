// Packet 029 round 3 (findings 1, 2, 3 and 5): the request gate of the session, for every board
// request. The app calls `endSession()` synchronously, in the same call that learns of the end,
// before React commits anything: a 4001, a 401 or 403 from /me, a screen 401, a sign-out, an
// account change and a session signal of a sibling tab (PM-108 A, PM-109 A). A screen reads
// `sessionMark()` when it mounts, and `sessionOpen(mark)` before and after each request. So a
// screen mounted before the end never sends again, and no late answer of it applies.

let ended = 0;

export type SessionMark = number;

export function sessionMark(): SessionMark {
  return ended;
}

export function sessionOpen(mark: SessionMark): boolean {
  return mark === ended;
}

export function endSession(): void {
  ended += 1;
}
