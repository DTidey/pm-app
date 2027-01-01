// Packet 160 (PUB-02, AC-20, AC-29): one paged list of a project page section, 50 to a page, with
// Load more. Packet 162 moved it here from `useUpdateList.ts`, so the written updates and the
// risks/issues register share it. `load` reads one page. A new `load` (a new filter) reads the
// first page again.
//
// The list reads its first page on mount, on each new `signal` (a live change or a confirmed
// subscription), when `refreshes` rises (Refresh), when `load` changes and on `read()` after an own
// write. The newest first-page read wins. A first-page read also drops a Load more answer that is
// still due.
//
// Fail closed (AC-29): a withdrawal signal sets the closed read flag. Only an ok first-page answer
// clears it. While it is set, a failed first-page read hides the list and Load more does nothing,
// so a withdrawn record never stays shown. A read that replaces the withdrawal read keeps the flag.
// An own withdrawal and a refusal that names a withdrawn record drop the item at once and read with
// the flag set.
import { useCallback, useEffect, useRef, useState } from "react";

import type { ApiResult, Interaction, OnSignedOut } from "./api";

// A new object for each live reload. `withdrawn`: the window held a `withdrawn` change.
export interface ListSignal {
  withdrawn: boolean;
}

export interface ListPage<T> {
  items: T[];
  next_cursor: string | null;
}

export interface ShownPage<T> {
  items: T[];
  cursor: string | null;
}

export interface PagedList<T> {
  shown: ShownPage<T> | null;
  problem: string;
  loadingMore: boolean;
  // A first-page read. `withdrawal`: the read follows a withdrawal, so it sets the closed read flag.
  read: (withdrawal?: boolean) => void;
  more: () => Promise<void>;
  // Removes one item from the shown list at once, for example after an own withdrawal.
  drop: (id: string) => void;
}

export type PageLoad<T> = (cursor: string | null, interaction: Interaction) => Promise<ApiResult<ListPage<T>>>;

export interface PagedListOptions<T> {
  // A stable function (useCallback). A new function reads the first page again.
  load: PageLoad<T>;
  // The plural noun of the messages, for example "updates".
  noun: string;
  // False: the list neither reads nor shows anything (a closed administrator list).
  active: boolean;
  signal: ListSignal;
  refreshes: number;
  onSignedOut: OnSignedOut;
}

function useMounted() {
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  return mounted;
}

// The shown list, its message and the request bookkeeping of one list.
function useListCore<T>(onSignedOut: OnSignedOut, noun: string) {
  const [shown, setShown] = useState<ShownPage<T> | null>(null);
  const [problem, setProblem] = useState("");
  const [loadingMore, setLoadingMore] = useState(false);
  // The newest first-page read and the newest Load more. A first-page read raises both.
  const firstReads = useRef(0);
  const moreReads = useRef(0);
  // AC-29: set by a withdrawal, cleared only by an ok first-page answer.
  const closedRead = useRef(false);
  // SES-01 item 3: the first read comes with the opening of the page or the list, a user action.
  const opened = useRef(false);
  const onSignedOutRef = useRef(onSignedOut);
  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  });
  const mounted = useMounted();
  return { noun, shown, setShown, problem, setProblem, loadingMore, setLoadingMore, firstReads, moreReads, closedRead, opened, onSignedOutRef, mounted };
}

type ListCore<T> = ReturnType<typeof useListCore<T>>;

function answerFirst<T>(core: ListCore<T>, result: ApiResult<ListPage<T>>) {
  if (result.kind === "ok") {
    core.closedRead.current = false;
    core.setShown({ items: result.data.items, cursor: result.data.next_cursor });
    core.setProblem("");
  } else if (result.kind === "signed-out") {
    core.onSignedOutRef.current(result.reason);
  } else if (result.kind === "forbidden" || result.kind === "not-found") {
    core.setShown(null); // no record stays after a denial
    core.setProblem(`You cannot read these ${core.noun}.`);
  } else if (core.closedRead.current) {
    core.setShown(null); // AC-29: the shown list can hold the withdrawn record
    core.setProblem(`The ${core.noun} did not reload. Try Refresh.`);
  } else {
    core.setProblem(`The ${core.noun} did not load. Try Refresh.`);
  }
}

function answerMore<T>(core: ListCore<T>, before: ShownPage<T>, result: ApiResult<ListPage<T>>) {
  if (result.kind === "ok") {
    core.setShown({ items: [...before.items, ...result.data.items], cursor: result.data.next_cursor });
    core.setProblem("");
  } else if (result.kind === "signed-out") {
    core.onSignedOutRef.current(result.reason);
  } else if (result.kind === "forbidden" || result.kind === "not-found") {
    core.setShown(null);
    core.setProblem(`You cannot read these ${core.noun}.`);
  } else {
    core.setProblem(`More ${core.noun} did not load. Try again.`);
  }
}

// One first-page read. The newest one wins, and it drops a Load more answer that is still due.
function useFirstPage<T>(core: ListCore<T>, load: PageLoad<T>) {
  const { firstReads, moreReads, closedRead, opened, mounted, setLoadingMore } = core;
  const coreRef = useRef(core);
  useEffect(() => {
    coreRef.current = core;
  });
  return useCallback(
    (withdrawal: boolean) => {
      if (withdrawal) {
        closedRead.current = true;
      }
      const request = ++firstReads.current;
      moreReads.current += 1;
      const interaction = opened.current ? "background" : "user";
      opened.current = true;
      setLoadingMore(false);
      void load(null, interaction).then((result) => {
        if (request === firstReads.current && mounted.current) {
          answerFirst(coreRef.current, result);
        }
      });
    },
    [load, firstReads, moreReads, closedRead, opened, mounted, setLoadingMore],
  );
}

// Reads on mount, on each new signal, on a new `load` and on Refresh. A closed list shows nothing.
// Packet 162: a new `load` (a new filter) drops the shown rows at once. So Load more cannot send
// an old cursor with the new filter, and a failed read never shows rows of the old filter. A
// filter change is an explicit user action (SES-01 implementation item 3), so its first read sends
// the user marker.
function useListReads<T>(core: ListCore<T>, send: (withdrawal: boolean) => void, options: PagedListOptions<T>) {
  const { active, signal, refreshes, load } = options;
  const { firstReads, moreReads, closedRead, opened, setShown, setProblem } = core;
  const lastSignal = useRef<ListSignal | null>(null);
  const lastLoad = useRef(load);
  useEffect(() => {
    if (load !== lastLoad.current) {
      lastLoad.current = load;
      opened.current = false;
      setShown(null);
      setProblem("");
    }
    if (!active) {
      firstReads.current += 1;
      moreReads.current += 1;
      closedRead.current = false;
      opened.current = false;
      lastSignal.current = signal;
      setShown(null);
      setProblem("");
      return;
    }
    const fromWithdrawal = signal !== lastSignal.current && signal.withdrawn;
    lastSignal.current = signal;
    send(fromWithdrawal);
  }, [active, signal, refreshes, load, send, firstReads, moreReads, closedRead, opened, setShown, setProblem]);
}

// Load more: its answer counts only when no first-page read started after it.
function useLoadMore<T>(core: ListCore<T>, load: PageLoad<T>) {
  return async () => {
    const before = core.shown;
    if (before === null || before.cursor === null || core.loadingMore || core.closedRead.current) {
      return;
    }
    const request = ++core.moreReads.current;
    core.setLoadingMore(true);
    const result = await load(before.cursor, "user");
    if (request !== core.moreReads.current || !core.mounted.current) {
      return;
    }
    core.setLoadingMore(false);
    answerMore(core, before, result);
  };
}

export function usePagedList<T extends { id: string }>(options: PagedListOptions<T>): PagedList<T> {
  const { load, active } = options;
  const core = useListCore<T>(options.onSignedOut, options.noun);
  const send = useFirstPage(core, load);
  useListReads(core, send, options);
  const more = useLoadMore(core, load);
  const activeRef = useRef(active);
  useEffect(() => {
    activeRef.current = active;
  });
  const read = useCallback(
    (withdrawal = false) => {
      if (activeRef.current) {
        send(withdrawal);
      }
    },
    [send],
  );
  const { setShown } = core;
  const drop = useCallback(
    (id: string) => {
      setShown((before) => (before === null ? null : { ...before, items: before.items.filter((item) => item.id !== id) }));
    },
    [setShown],
  );
  return { shown: core.shown, problem: core.problem, loadingMore: core.loadingMore, read, more, drop };
}
