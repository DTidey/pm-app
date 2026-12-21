// Packet 031: the data and the requests of the inbox page (NT-03, AC-21).
//
// The request rule of My tasks (packet 024): a request starts only while the page is open, and
// its answer changes nothing after the page closed. A late 401 still reaches the app shell. The
// newest load wins: an answer of an older load, and a Load more of an older load, change nothing.
// Rows are keyed by notification ID, so no row shows twice.
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import {
  type OnSignedOut,
  type ApiResult,
  type Interaction,
  type SessionHandle,
  currentSession,
  inSession,
  isCurrentSession,
} from "./api";
import { type InboxRange, type ReadPage, mergeById, readDone, refreshRange } from "./inboxRange";
import {
  type InboxItem,
  type InboxPage,
  type InboxState,
  getInboxPage,
  markAllRead,
  markRead,
} from "./notificationsApi";
import { MountInteraction } from "./useApiData";

interface Shown {
  page: InboxPage;
  state: InboxState;
  load: number;
  // Packet 051 round 2: the session that read the page. Load more stays in it.
  session: SessionHandle | null;
  // Packet 032 round 4: the first row after the loaded range (`inboxRange.ts`). Null: the range
  // ends the list. Undefined: not read yet, or its read failed.
  next: string | null | undefined;
}

export { mergeById };

export interface InboxData {
  result: ApiResult<InboxPage> | null;
  busy: boolean;
  pending: ReadonlySet<string>;
  markFailed: boolean;
  load: (interaction: Interaction) => Promise<void>;
  reload: () => Promise<void>;
  loadMore: () => Promise<void>;
  markOne: (id: string) => Promise<void>;
  markAll: () => Promise<void>;
}

export interface InboxCallbacks {
  onSignedOut: OnSignedOut;
  // The unread count can have changed: the indicator reads it again.
  onCountChanged: () => void;
  // Round 3 (AC-29): a 403 on a mark. The app shell checks the session and the role again.
  onAccessLost?: () => void;
  // Packet 032 round 5: false when a poll must not start its refresh now.
  liveStart?: () => boolean;
}

// The shown range of `state`. Rows of another filter are no range of this one.
function rangeOf(shown: Shown | null, state: InboxState): InboxRange {
  if (shown === null || shown.state !== state) {
    return { items: [], next_cursor: null, next: null };
  }
  return { items: shown.page.items, next_cursor: shown.page.next_cursor, next: shown.next };
}

export function useInbox(
  state: InboxState,
  csrfToken: string,
  callbacks: InboxCallbacks,
  liveRefresh = 0,
): InboxData {
  const mountInteraction = useContext(MountInteraction);
  const [result, setResult] = useState<ApiResult<InboxPage> | null>(null);
  const [busyShown, setBusyShown] = useState(false);
  // A load, reload or Load more in flight. Load more waits for it.
  const busy = useRef(false);
  const markBusy = useCallback((on: boolean) => {
    busy.current = on;
    setBusyShown(on);
  }, []);
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set());
  const [markFailed, setMarkFailed] = useState(false);
  const open = useRef(false);
  const loads = useRef(0);
  const shown = useRef<Shown | null>(null);
  const marking = useRef(new Set<string>());
  const latest = useRef({ state, csrfToken, callbacks });
  useLayoutEffect(() => {
    latest.current = { state, csrfToken, callbacks };
  });

  // Set below, once `denied()` exists. `request()` reads it at answer time.
  const deniedRef = useRef<() => void>(() => undefined);
  const request = useCallback(async <T,>(call: () => Promise<ApiResult<T>>) => {
    if (!open.current) {
      return null;
    }
    const answer = await call();
    if (answer.kind === "signed-out") {
      latest.current.callbacks.onSignedOut(answer.reason); // the app shell checks the session of the 401
    }
    // Round 5 (PM-51 B): one rule for every inbox request. A 403 goes to the shell denial, and
    // the caller sees no answer.
    if (answer.kind === "forbidden" && open.current) {
      deniedRef.current();
      return null;
    }
    return open.current ? answer : null;
  }, []);

  // `after`: the first row after the shown range, from a refresh or an edit. Without it, a page
  // with no cursor ends the list, and the row after a page with a cursor is not read yet.
  const show = useCallback(
    (
      next: ApiResult<InboxPage>,
      from: InboxState,
      load: number,
      session: SessionHandle | null,
      after?: string | null,
    ) => {
      const row = after !== undefined ? after : next.kind === "ok" && next.data.next_cursor === null ? null : undefined;
      shown.current = next.kind === "ok" ? { page: next.data, state: from, load, session, next: row } : null;
      setResult(next);
    },
    [],
  );

  // Packet 032 round 4 (PM-125 B): when a page loads, read the row that Load more shows first and
  // save it. The read is background traffic. It applies only while the same range is shown.
  const learnNext = useCallback(
    async (state: InboxState, load: number, session: SessionHandle | null, cursor: string | null) => {
      if (cursor === null) {
        return;
      }
      const answer = await request(() => inSession(session, () => getInboxPage(state, cursor, "background")));
      const now = shown.current;
      if (answer?.kind === "ok" && now !== null && now.load === load && now.page.next_cursor === cursor) {
        now.next = answer.data.items[0]?.id ?? null;
      }
    },
    [request],
  );

  // A new first page of the chosen filter. The newest load wins.
  const load = useCallback(
    async (interaction: Interaction) => {
      const current = ++loads.current;
      const from = latest.current.state;
      const session = currentSession();
      markBusy(true);
      const answer = await request(() => inSession(session, () => getInboxPage(from, null, interaction)));
      if (answer === null || current !== loads.current) {
        return;
      }
      markBusy(false);
      show(answer, from, current, session);
      if (answer.kind === "ok") {
        void learnNext(from, current, session, answer.data.next_cursor);
      }
    },
    [request, show, learnNext],
  );

  // Build-plan condition 1 of DEC-45 (AT-64): `created_at` is the transaction start time, so a
  // late commit can sort below the old top row or below the old bottom row. A "newer than the
  // top" read misses it. This refresh never filters by time: it reads again from the top and then
  // replaces the list. Packet 032 round 4: it reads until it reaches the saved first row after the
  // loaded range, and shows every row above it (`inboxRange.ts`). A refetch is background traffic
  // (SES-01 item 3). Packet 032 calls it on a live event, a reconnect and a poll.
  const refetch = useCallback(async () => {
    const current = ++loads.current;
    const from = latest.current.state;
    const old = rangeOf(shown.current, from);
    // Packet 051 round 2: every page of the refetch belongs to the session of its start.
    const session = currentSession();
    markBusy(true);
    let items: InboxItem[] = [];
    const pages: ReadPage[] = [];
    let cursor: string | null = null;
    let last: ApiResult<InboxPage> | null = null;
    do {
      const after: string | null = cursor;
      const answer: ApiResult<InboxPage> | null = await request(() =>
        inSession(session, () => getInboxPage(from, after, "background")),
      );
      if (answer === null || current !== loads.current) {
        return;
      }
      if (answer.kind !== "ok") {
        last = answer;
        break;
      }
      items = mergeById(items, answer.data.items);
      pages.push(answer.data);
      cursor = answer.data.next_cursor;
      last = answer;
    } while (cursor !== null && !readDone(items, old));
    markBusy(false);
    if (last?.kind !== "ok") {
      show(last ?? { kind: "error" }, from, current, session);
      return;
    }
    const range = refreshRange(pages, old);
    const page = { items: range.items, total: last.data.total, next_cursor: range.next_cursor };
    show({ kind: "ok", data: page }, from, current, session, range.next);
  }, [request, show]);

  const loadMore = useCallback(async () => {
    const from = shown.current;
    if (from === null || from.page.next_cursor === null || from.load !== loads.current || busy.current) {
      return;
    }
    const cursor = from.page.next_cursor;
    markBusy(true);
    const answer = await request(() => inSession(from.session, () => getInboxPage(from.state, cursor, "user")));
    // Only for the same load: a newer load or a reload makes this answer stale. A Mark read in
    // between changed the shown rows, so the answer appends to the rows shown now.
    if (answer === null || from.load !== loads.current) {
      return;
    }
    markBusy(false);
    if (answer.kind !== "ok") {
      show(answer, from.state, from.load, from.session);
      return;
    }
    const items = mergeById(shown.current?.page.items ?? from.page.items, answer.data.items);
    // The loaded range now ends at the end of the answer. Round 4: read the row after it.
    show({ kind: "ok", data: { ...answer.data, items } }, from.state, from.load, from.session);
    void learnNext(from.state, from.load, from.session, answer.data.next_cursor);
  }, [request, show, learnNext]);

  // Round 3 (NT-02, AC-29): a 403 on a mark means the role changed. Drop every pending read, clear
  // the rows and labels at once, and let the app shell check the session again.
  const denied = useCallback(() => {
    loads.current += 1;
    markBusy(false);
    show({ kind: "forbidden" }, latest.current.state, loads.current, null);
    latest.current.callbacks.onAccessLost?.();
  }, [markBusy, show]);
  useLayoutEffect(() => {
    deniedRef.current = denied;
  });

  // Change the shown rows in place. A row that is not shown any more changes nothing.
  const edit = useCallback(
    (change: (items: InboxItem[]) => InboxItem[], totalDelta = 0) => {
      const from = shown.current;
      if (from === null) {
        return;
      }
      const items = change(from.page.items);
      const page = { ...from.page, items, total: Math.max(from.page.total + totalDelta, 0) };
      show({ kind: "ok", data: page }, from.state, from.load, from.session, from.next);
    },
    [show],
  );

  const setMarking = (id: string, on: boolean) => {
    if (on) {
      marking.current.add(id);
    } else {
      marking.current.delete(id);
    }
    setPending(new Set(marking.current));
  };

  // One request per row at a time: a second click while the first is pending sends nothing.
  const markOne = useCallback(
    async (id: string) => {
      if (marking.current.has(id)) {
        return;
      }
      setMarking(id, true);
      setMarkFailed(false);
      // Packet 051 round 3: the follow-up reads run only while the session of the write is current.
      const session = currentSession();
      const answer = await request(() => markRead(id, latest.current.csrfToken));
      setMarking(id, false);
      if (answer === null) {
        return;
      }
      const current = isCurrentSession(session);
      const reload = () => (current ? void refetch() : undefined);
      if (answer.kind === "ok") {
        edit((items) => items.map((item) => (item.id === id ? { ...item, read: true } : item)));
        // Round 4 (NT-03, PM-50 A): a pending filter load can still hold the row as unread, and
        // the Unread view must lose the row. reload() starts a new load generation and reads the
        // active filter again, as background traffic without the marker (SES-01 item 3).
        reload();
      } else if (answer.kind === "not-found") {
        // NT-02: the row is gone or its task is not readable now. It leaves the list.
        edit((items) => items.filter((item) => item.id !== id), -1);
        // Round 2 (NT-03): the next cursor can anchor on the removed row, which now gives 400.
        // Round 3 (AC-29): an older pending load can still hold the row. reload() starts a new
        // load generation, so every pending read is dropped, and reads the active filter again.
        reload();
      } else if (answer.kind !== "signed-out") {
        setMarkFailed(true);
      }
      if (answer.kind !== "signed-out" && current) {
        latest.current.callbacks.onCountChanged();
      }
    },
    [request, edit, refetch],
  );

  const markAll = useCallback(async () => {
    setMarkFailed(false);
    const session = currentSession();
    const answer = await request(() => markAllRead(latest.current.csrfToken));
    if (answer === null || answer.kind === "signed-out") {
      return;
    }
    if (answer.kind !== "ok") {
      setMarkFailed(true);
    }
    // Packet 051 round 3: the write result shows. The refresh runs only in the session of the write.
    if (!isCurrentSession(session)) {
      return;
    }
    latest.current.callbacks.onCountChanged();
    await refetch();
  }, [request, refetch]);

  useLayoutEffect(() => {
    open.current = true;
    return () => {
      open.current = false;
      loads.current += 1;
    };
  }, []);

  // NT-03: opening the inbox refreshes the count. Each filter change starts a new load.
  const first = useRef(true);
  useEffect(() => {
    const interaction = first.current ? mountInteraction() : "user";
    if (first.current) {
      latest.current.callbacks.onCountChanged();
    }
    first.current = false;
    void load(interaction);
  }, [state, load, mountInteraction]);

  // Packet 032: each change of the feed signal after the mount refreshes from the top.
  const seenRefresh = useRef(liveRefresh);
  useEffect(() => {
    if (liveRefresh !== seenRefresh.current) {
      seenRefresh.current = liveRefresh;
      if (latest.current.callbacks.liveStart?.() === false) {
        return;
      }
      void refetch();
    }
  }, [liveRefresh, refetch]);

  return { result, busy: busyShown, pending, markFailed, load, reload: refetch, loadMore, markOne, markAll };
}
