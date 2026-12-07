// Packet 017: Load more for each column (KX-04). The board answer gives the first page of each
// column. Load more appends the next page. A changed column (409) or a cursor that the server
// refuses (400) reloads the loaded range of that column, as the server returns it.
//
// Review round 1: each column has a request generation. A reload or a Load more starts a new
// generation, and an answer of an older generation changes nothing. So a late Load more answer
// never writes an old order over a newer reload. A reload of a long column follows the cursors,
// so every loaded card comes back. A failed reload says so, and the Done column keeps the Done
// window of its last answer (KX-05).
//
// Review round 2: every column request also belongs to one board answer. When a new board answer
// arrives (a refresh, a move, another sort), every pending column request becomes stale, and a
// pending Load more ends. A column answer never writes into another board answer.
import { useLayoutEffect, useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";
import type { BoardColumn, ColumnPage, ColumnRequest, DoneWindow, ProjectBoard } from "./boardApi";
import type { WorkflowState } from "./labels";

export type FetchColumn = (
  status: WorkflowState,
  request: Pick<ColumnRequest, "cursor" | "limit">,
  interaction: Interaction,
) => Promise<ApiResult<ColumnPage>>;

// The result of a column reload. "stale": a newer request of the column took over, so this one
// changed nothing and says nothing.
export type ReloadOutcome =
  | { kind: "ok" }
  | { kind: "failed"; message: string }
  | { kind: "stale" };

// Columns that changed after the board answer. They belong to that answer only, so a new board
// answer (a reload, a move, another sort) drops them.
interface Changed {
  board: ProjectBoard;
  columns: Partial<Record<WorkflowState, BoardColumn>>;
  doneWindow?: DoneWindow;
}

const FIRST_PAGE = 50;
const MAX_PAGE = 200; // the server limit of one request
const RELOAD_ATTEMPTS = 2; // a column that changes during the reload starts it once more
export const RELOADED = "The column is reloaded.";
const RELOAD_FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  forbidden: "You no longer have access to this board. Reload the page.",
  "not-found": "This project was not found. Reload the page.",
};
const RELOAD_FAILED = "The column did not reload. Reload the page.";
const COLUMN_CHANGED = "This column changed.";
const LOAD_FAILED = "More cards did not load.";

type Fetched =
  | { kind: "ok"; column: BoardColumn; doneWindow: DoneWindow | null }
  | { kind: "retry" }
  | { kind: "failed"; message: string }
  | { kind: "stale" };

function pageOf(page: ColumnPage, items = page.items): BoardColumn {
  return { status: page.status, items, total: page.total, next_cursor: page.next_cursor };
}

// The reason of a request failure, with the result of the reload after it.
export function withReload(reason: string, outcome: ReloadOutcome): string {
  if (outcome.kind === "ok") {
    return `${reason} ${RELOADED}`;
  }
  return outcome.kind === "failed" ? `${reason} ${outcome.message}` : reason;
}

export function useColumnPages(
  board: ProjectBoard | null,
  fetchColumn: FetchColumn,
  onSignedOut: () => void,
  report: (notice: string, alert: string) => void,
) {
  const [changed, setChanged] = useState<Changed | null>(null);
  const [loading, setLoading] = useState<WorkflowState | null>(null);
  const loadingRef = useRef<WorkflowState | null>(null);
  const generations = useRef<Partial<Record<WorkflowState, number>>>({});

  const current = changed?.board === board ? changed : null;
  const columns: BoardColumn[] =
    board?.columns.map((column) => current?.columns[column.status] ?? column) ?? [];
  const doneWindow = current?.doneWindow ?? board?.done_window ?? null;

  // The newest columns, for a caller that kept an older render (for example a pending reorder).
  const latest = useRef(columns);
  useLayoutEffect(() => {
    latest.current = columns;
  });

  // The board answer that the screen shows now. A layout effect sets it in the commit of a new
  // board answer, before any later answer can run its callback.
  const shownBoard = useRef(board);
  useLayoutEffect(() => {
    if (shownBoard.current !== board) {
      shownBoard.current = board;
      loadingRef.current = null;
      setLoading(null); // a pending Load more of the old board answer ends
    }
  }, [board]);

  const start = (status: WorkflowState) => {
    const owner = board;
    const generation = (generations.current[status] ?? 0) + 1;
    generations.current[status] = generation;
    return () => generations.current[status] === generation && shownBoard.current === owner;
  };

  const setLoadingOf = (status: WorkflowState | null) => {
    loadingRef.current = status;
    setLoading(status);
  };

  const replace = (owner: ProjectBoard, column: BoardColumn, window: DoneWindow | null) => {
    if (shownBoard.current !== owner) {
      return; // an answer of an older board answer changes nothing
    }
    setChanged((previous) => {
      const kept = previous?.board === owner ? previous : { board: owner, columns: {} };
      return {
        ...kept,
        columns: { ...kept.columns, [column.status]: column },
        doneWindow: window ?? kept.doneWindow,
      };
    });
  };

  // The loaded range of a column: a first page of at least FIRST_PAGE cards, then the next pages
  // until `loaded` cards are back or the column ends (at most MAX_PAGE cards per request).
  const fetchRange = async (
    status: WorkflowState,
    loaded: number,
    isCurrent: () => boolean,
  ): Promise<Fetched> => {
    const first = Math.min(Math.max(loaded, FIRST_PAGE), MAX_PAGE);
    let request: Pick<ColumnRequest, "cursor" | "limit"> = { limit: first };
    let items: BoardColumn["items"] = [];
    for (;;) {
      const outcome = await fetchColumn(status, request, "background");
      if (!isCurrent()) {
        return { kind: "stale" };
      }
      if (outcome.kind === "signed-out") {
        onSignedOut();
        return { kind: "stale" };
      }
      if (outcome.kind === "conflict" && request.cursor !== undefined) {
        return { kind: "retry" }; // the column changed between two pages of this reload
      }
      if (outcome.kind !== "ok") {
        return { kind: "failed", message: RELOAD_FAILURES[outcome.kind] ?? RELOAD_FAILED };
      }
      items = [...items, ...outcome.data.items];
      const cursor = outcome.data.next_cursor;
      if (items.length >= loaded || cursor === null) {
        return { kind: "ok", column: pageOf(outcome.data, items), doneWindow: outcome.data.done_window };
      }
      request = { cursor, limit: Math.min(loaded - items.length, MAX_PAGE) };
    }
  };

  // KX-04: reload the loaded range of one column from the server (at least the first page). It
  // ends a pending Load more of the column.
  const reloadColumn = async (status: WorkflowState): Promise<ReloadOutcome> => {
    const owner = board;
    if (owner === null) {
      return { kind: "stale" };
    }
    const isCurrent = start(status);
    if (loadingRef.current === status) {
      setLoadingOf(null);
    }
    const loaded = latest.current.find((column) => column.status === status)?.items.length ?? 0;
    for (let attempt = 1; attempt <= RELOAD_ATTEMPTS; attempt++) {
      const fetched = await fetchRange(status, loaded, isCurrent);
      if (fetched.kind === "ok") {
        replace(owner, fetched.column, fetched.doneWindow);
        return { kind: "ok" };
      }
      if (fetched.kind !== "retry") {
        return fetched;
      }
    }
    return { kind: "failed", message: RELOAD_FAILED };
  };

  const loadMore = async (status: WorkflowState) => {
    const owner = board;
    const column = columns.find((each) => each.status === status);
    if (owner === null || column?.next_cursor == null || loadingRef.current !== null) {
      return;
    }
    const isCurrent = start(status);
    setLoadingOf(status);
    report("", "");
    const outcome = await fetchColumn(status, { cursor: column.next_cursor }, "user");
    if (!isCurrent()) {
      return; // a reload of the column took over and ended this Load more
    }
    if (outcome.kind === "signed-out") {
      onSignedOut();
    } else if (outcome.kind === "ok") {
      const items = [...column.items, ...outcome.data.items];
      replace(owner, pageOf(outcome.data, items), outcome.data.done_window);
    } else {
      const reason = outcome.kind === "conflict" ? COLUMN_CHANGED : LOAD_FAILED;
      const reload = await reloadColumn(status);
      if (reload.kind !== "stale") {
        report("", withReload(reason, reload));
      }
      return;
    }
    setLoadingOf(null);
  };

  return { columns, doneWindow, loading, loadMore, reloadColumn };
}
