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

// Packet 029 round 5 (blocker 1, AC13, AC16): a session doubt. A 4003 eviction, a live close (a
// reconnect) and a session signal raise one. After a doubt, the cookie can belong to another
// account, and the tab still shows the user bar of the last user. A board answer of a request
// that started during an open doubt is shown only after /me confirms that user. If the user
// differs, the app runs the account-change purge and the answer is dropped.
// A doubt ends when /me confirms the shown user, or when a live connection gets its first valid
// frame: the server accepted `hello` with the CSRF token of the shown session.
let doubt = 0;
let settled = 0;
let confirmer: (() => Promise<boolean>) | null = null;
let pending: { mark: number; answer: Promise<boolean> } | null = null;

export type DoubtMark = number;

export function currentDoubt(): DoubtMark {
  return doubt;
}

export function raiseDoubt(): void {
  doubt += 1;
}

// The doubt to resolve for a request that starts now, or 0 when no doubt is open.
export function doubtMark(): DoubtMark {
  return settled >= doubt ? 0 : doubt;
}

export function settleDoubt(mark: DoubtMark = doubt): void {
  settled = Math.max(settled, mark);
}

// The app registers the /me check. It returns true when /me confirms the shown user, and it runs
// the account-change purge otherwise.
export function registerConfirmer(check: (() => Promise<boolean>) | null): void {
  confirmer = check;
  pending = null;
}

// True when the answer of a request that started at `mark` can be shown.
export function confirmSession(mark: DoubtMark): Promise<boolean> {
  if (mark === 0 || settled >= mark || confirmer === null) {
    return Promise.resolve(true);
  }
  if (pending === null || pending.mark < mark) {
    const current = doubt;
    const check = confirmer;
    const answer = check().then(
      (same) => {
        if (same) {
          settleDoubt(current);
        }
        return same;
      },
      () => false,
    );
    pending = { mark: current, answer };
    void answer.then(() => {
      if (pending?.answer === answer) {
        pending = null;
      }
    });
  }
  return pending.answer;
}

// Tests only: no open doubt and no check.
export function resetDoubt(): void {
  settled = doubt;
  confirmer = null;
  pending = null;
}
