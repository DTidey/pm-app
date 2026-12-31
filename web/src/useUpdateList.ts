// Packet 160 (spec 147 section c, PUB-02, AC-20, AC-29): one list of written updates, newest first,
// 50 to a page, with Load more. The ordinary list goes to every reader. The `includeWithdrawn` list
// is the administrator list.
//
// The list reads its first page on mount, on each new `signal` (a live change or a confirmed
// subscription), when `refreshes` rises (Refresh) and on `read()` after an own write. The newest
// first-page read wins. A first-page read also drops a Load more answer that is still due.
//
// Fail closed (AC-29): a withdrawal signal sets the closed read flag. Only an ok first-page answer
// clears it. While it is set, a failed first-page read hides the list and Load more does nothing,
// so a withdrawn update never stays shown. A read that replaces the withdrawal read keeps the flag.
// An own withdrawal and a refusal that names a withdrawn update drop the item at once and read with
// the flag set.
import { useCallback, useEffect, useRef, useState } from "react";

import type { ApiResult, OnSignedOut } from "./api";
import { type UpdatePage, type UpdateView, listUpdates } from "./updatesApi";

// A new object for each live reload. `withdrawn`: the window held a `withdrawn` change.
export interface UpdateSignal {
  withdrawn: boolean;
}

export interface ShownUpdates {
  items: UpdateView[];
  cursor: string | null;
}

export interface UpdateList {
  shown: ShownUpdates | null;
  problem: string;
  loadingMore: boolean;
  // A first-page read. `withdrawal`: the read follows a withdrawal, so it sets the closed read flag.
  read: (withdrawal?: boolean) => void;
  more: () => Promise<void>;
  // Removes one update from the shown list at once, for example after an own withdrawal.
  drop: (updateId: string) => void;
}

interface ListOptions {
  projectId: string;
  includeWithdrawn: boolean;
  // False: the list neither reads nor shows anything (a closed administrator list).
  active: boolean;
  signal: UpdateSignal;
  refreshes: number;
  onSignedOut: OnSignedOut;
}

const DENIED = "You cannot read these updates.";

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
function useListCore(onSignedOut: OnSignedOut) {
  const [shown, setShown] = useState<ShownUpdates | null>(null);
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
  return { shown, setShown, problem, setProblem, loadingMore, setLoadingMore, firstReads, moreReads, closedRead, opened, onSignedOutRef, mounted };
}

type ListCore = ReturnType<typeof useListCore>;

function answerFirst(core: ListCore, result: ApiResult<UpdatePage>) {
  if (result.kind === "ok") {
    core.closedRead.current = false;
    core.setShown({ items: result.data.items, cursor: result.data.next_cursor });
    core.setProblem("");
  } else if (result.kind === "signed-out") {
    core.onSignedOutRef.current(result.reason);
  } else if (result.kind === "forbidden" || result.kind === "not-found") {
    core.setShown(null); // no update stays after a denial
    core.setProblem(DENIED);
  } else if (core.closedRead.current) {
    core.setShown(null); // AC-29: the shown list can hold the withdrawn update
    core.setProblem("The updates did not reload. Try Refresh.");
  } else {
    core.setProblem("The updates did not load. Try Refresh.");
  }
}

function answerMore(core: ListCore, before: ShownUpdates, result: ApiResult<UpdatePage>) {
  if (result.kind === "ok") {
    core.setShown({ items: [...before.items, ...result.data.items], cursor: result.data.next_cursor });
    core.setProblem("");
  } else if (result.kind === "signed-out") {
    core.onSignedOutRef.current(result.reason);
  } else if (result.kind === "forbidden" || result.kind === "not-found") {
    core.setShown(null);
    core.setProblem(DENIED);
  } else {
    core.setProblem("More updates did not load. Try again.");
  }
}

// One first-page read. The newest one wins, and it drops a Load more answer that is still due.
function useFirstPage(core: ListCore, projectId: string, includeWithdrawn: boolean) {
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
      void listUpdates(projectId, null, includeWithdrawn, interaction).then((result) => {
        if (request === firstReads.current && mounted.current) {
          answerFirst(coreRef.current, result);
        }
      });
    },
    [projectId, includeWithdrawn, firstReads, moreReads, closedRead, opened, mounted, setLoadingMore],
  );
}

// Reads on mount, on each new signal and on Refresh. A closed list shows nothing.
function useListReads(core: ListCore, send: (withdrawal: boolean) => void, options: ListOptions) {
  const { active, signal, refreshes } = options;
  const { firstReads, moreReads, closedRead, opened, setShown, setProblem } = core;
  const lastSignal = useRef<UpdateSignal | null>(null);
  useEffect(() => {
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
  }, [active, signal, refreshes, send, firstReads, moreReads, closedRead, opened, setShown, setProblem]);
}

// Load more: its answer counts only when no first-page read started after it.
function useLoadMore(core: ListCore, projectId: string, includeWithdrawn: boolean) {
  return async () => {
    const before = core.shown;
    if (before === null || before.cursor === null || core.loadingMore || core.closedRead.current) {
      return;
    }
    const request = ++core.moreReads.current;
    core.setLoadingMore(true);
    const result = await listUpdates(projectId, before.cursor, includeWithdrawn, "user");
    if (request !== core.moreReads.current || !core.mounted.current) {
      return;
    }
    core.setLoadingMore(false);
    answerMore(core, before, result);
  };
}

export function useUpdateList(options: ListOptions): UpdateList {
  const { projectId, includeWithdrawn, active } = options;
  const core = useListCore(options.onSignedOut);
  const send = useFirstPage(core, projectId, includeWithdrawn);
  useListReads(core, send, options);
  const more = useLoadMore(core, projectId, includeWithdrawn);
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
    (updateId: string) => {
      setShown((before) => (before === null ? null : { ...before, items: before.items.filter((item) => item.id !== updateId) }));
    },
    [setShown],
  );
  return { shown: core.shown, problem: core.problem, loadingMore: core.loadingMore, read, more, drop };
}
