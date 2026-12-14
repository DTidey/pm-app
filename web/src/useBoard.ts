// Packet 017, review round 3: the project board data and every board request, under one rule.
// The board runs at most one request at a time: board loads (first load, Refresh, focus, sort
// and Done scope changes), column reloads, Load more, moves, reorders and task creates all go
// through one serial queue. A write and the reload after it are one unit, and the reload reads
// the board answer that is current when it runs. Nothing moves on screen before the server
// answers (packet 013).
//
// Packet 024: the board filters (KX-03). Each filter change starts a new filter generation (packet
// 044 round 4: each sort and Done scope change too, so this is the view generation). A read
// of an older generation does not start, and its answer changes nothing. The change also aborts
// the reads in flight. Writes are never aborted.
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import {
  type ApiResult,
  type Interaction,
  type SessionHandle,
  currentSession,
  inSession,
  isCurrentSession,
} from "./api";
import {
  type ColumnPage,
  type DoneScope,
  type Placement,
  type ProjectBoard,
  type TaskCard,
  getBoard,
  getColumn,
  moveTask,
  reorderTask,
} from "./boardApi";
import { type BoardFilters, filterKey } from "./boardFilters";
import type { BoardOrder } from "./boardSort";
import { type ReloadOutcome, fetchRange, withReload } from "./columnRange";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";
import { getTask } from "./taskApi";
import { MountInteraction } from "./useApiData";

// A board answer with the order, the Done scope and the filters of its request. Column pages
// replace its columns and its Done window (KX-05). `generation` is the filter generation of the
// request (packet 024).
export interface BoardView {
  board: ProjectBoard;
  order: BoardOrder;
  done: DoneScope;
  filters: BoardFilters;
  generation: number;
  // Packet 051 round 2: the session that read the board. The column reads that extend this view
  // (Load more, the range reload) and the task read of a saved move stay in it.
  session: SessionHandle | null;
}

export interface Chosen {
  order: BoardOrder;
  done: DoneScope;
  filters: BoardFilters;
}

export type Report = (notice: string, alert: string) => void;
// Packet 044 (KX-08): `saved` names a saved move whose card the current board does not show.
// Round 3: `denied` clears that notice and its link when a board read denies access (AC-29).
export interface BoardNotes {
  saved: (card: TaskCard) => void;
  denied: () => void;
}
// Round 3 (RT-02): the drag state of the board. A background load waits for the drag end.
interface DragGate {
  active: boolean;
  deferred: boolean;
}
// The answers of a board read that deny access. They apply at once, also during a drag.
const DENIALS: ReadonlySet<Kind> = new Set<Kind>(["signed-out", "forbidden", "not-found"]);
type Kind = ApiResult<unknown>["kind"];

const MOVE_FAILURES: Partial<Record<Kind, string>> = {
  conflict: "This task changed.",
  forbidden: "You cannot move this task.",
  "not-found": "This task is no longer available.",
};
// Packet 023 (DEC-43): a task of a retired team does not leave Done. The server refuses the
// move, so the card stays in Done after the reload.
const TEAM_RETIRED = "The team of this task is retired, so the task stays in Done.";
// Packet 044: the drop position of a drag is not in the destination column any more.
const MOVE_PROBLEMS = new Map([
  ["team_retired", TEAM_RETIRED],
  ["reorder_conflict", "The cards of that column changed."],
]);
const REORDER_FAILURES: Partial<Record<Kind, string>> = {
  conflict: "This card moved.",
  forbidden: "You cannot reorder this task.",
  "not-found": "This task is no longer available.",
};

// What a unit of the queue needs. Each function reads the current state when it runs.
interface Context {
  projectId: string;
  // Review round 4: read when each write starts. A focus check can rotate the token.
  csrfToken: () => string;
  view: () => BoardView | null;
  apply: (next: ApiResult<BoardView>) => void;
  chosen: () => Chosen;
  // Packet 024: the current filter generation, and the abort signal of its reads.
  generation: () => number;
  signal: () => AbortSignal;
  newView: () => void;
  // Review round 5: every board request goes through `request`. It throws BoardClosed when the
  // board is closed (unmounted or replaced) as the request starts or as its answer arrives. The
  // unit then stops, so a closed board sends nothing more and applies nothing. Only a late 401
  // still reaches the app shell, because it ends the session.
  request: <T>(call: () => Promise<T>) => Promise<T>;
  setMounted: (on: boolean) => void;
  signedOut: () => void;
  report: Report;
  notes: () => BoardNotes;
  drag: DragGate;
  // Round 3 (KX-08): a saved move waits here until a load of the current view decides.
  moved: { card: TaskCard; status: WorkflowState } | null;
}

type Run = <T>(work: () => Promise<T>) => Promise<T>;

// The one rule of the board: every board request runs in this queue, one at a time, in the order
// it was started. A unit starts at once when the queue is idle, and after the unit before it
// otherwise. `busy` is true while a unit runs or waits. Review round 6: the queue is private to
// this module. Every caller goes through the guarded units of `useBoard`.
function useSerialQueue(): { busy: boolean; run: Run } {
  const tail = useRef<Promise<unknown>>(Promise.resolve());
  const count = useRef(0);
  const [pending, setPending] = useState(0);

  const run = useCallback(<T,>(work: () => Promise<T>): Promise<T> => {
    const idle = count.current === 0;
    count.current += 1;
    setPending(count.current);
    // The Promise constructor calls `work` at once and turns a throw into a rejection.
    const result = idle ? new Promise<T>((resolve) => resolve(work())) : tail.current.then(work);
    // A failed unit does not stop the queue.
    const settled = result.then(
      () => undefined,
      () => undefined,
    );
    tail.current = settled;
    void settled.then(() => {
      count.current -= 1;
      setPending(count.current);
    });
    return result;
  }, []);

  return { busy: pending > 0, run };
}

class BoardClosed extends Error {}

// Packet 024: the answer belongs to an older filter. The unit stops quietly, as for a closed board.
class FilterChanged extends BoardClosed {}

// Packet 024, final round: the follow-up read after a write. A filter change drops the read, and
// its answer changes nothing, but the unit goes on, so the write still reports its outcome. A
// closed board still stops the unit. The read of the new filter runs next in the queue.
async function followUp<T>(read: () => Promise<T>): Promise<T | null> {
  try {
    return await read();
  } catch (error) {
    if (error instanceof FilterChanged) {
      return null;
    }
    throw error;
  }
}

function ignoreClosed(error: unknown): undefined {
  if (error instanceof BoardClosed) {
    return undefined;
  }
  throw error;
}

function shows(view: BoardView | null, id: string): boolean {
  return view?.board.columns.some((column) => column.items.some((item) => item.id === id)) ?? false;
}

function columnOf(view: BoardView, status: WorkflowState) {
  return view.board.columns.find((column) => column.status === status);
}

// Packet 024: a board read of one filter generation. It does not start for an older generation,
// and its answer applies only while the generation is current. A 401 still ends the session.
async function read<T>(
  ctx: Context,
  generation: number,
  call: (signal: AbortSignal) => Promise<ApiResult<T>>,
): Promise<ApiResult<T>> {
  if (generation !== ctx.generation()) {
    throw new FilterChanged();
  }
  const answer = await ctx.request(() => call(ctx.signal()));
  if (generation !== ctx.generation()) {
    if (answer.kind === "signed-out") {
      ctx.signedOut();
    }
    throw new FilterChanged();
  }
  return answer;
}

// A board load. It uses the order, the Done scope and the filters chosen when it runs.
async function load(ctx: Context, interaction: Interaction): Promise<Kind> {
  const { order, done, filters } = ctx.chosen();
  const generation = ctx.generation();
  const session = currentSession();
  const answer = await read(ctx, generation, (signal) =>
    inSession(session, () => getBoard(ctx.projectId, done, order, interaction, filters, signal)),
  );
  if (answer.kind === "signed-out") {
    ctx.signedOut();
  }
  ctx.apply(
    answer.kind === "ok"
      ? { kind: "ok", data: { board: answer.data, order, done, filters, generation, session } }
      : answer,
  );
  if (answer.kind === "ok") {
    await decideSaved(ctx);
  }
  return answer.kind;
}

// KX-08 (round 3): the board answer of the current view decides the saved message of a pending
// move. A read that a view change dropped does not decide: the next read of the new view does.
//
// Round 4 (Codex finding 1, "permitted task link"): a card that the board does not show gets the
// task ID and the link only when the task read answers 200 for this user. The read runs in the
// current queue unit, so no other board request is in flight. A 403 or 404 gives the saved
// notice without the ID and the link. A 401 ends the session. A card on the board needs no read.
//
// Round 5 (Codex findings 1 and 2): the move notice names the task only here, after the board
// shows the card or the task read answers 200. The task read is a view read: a view change
// aborts it and frees the queue, and a late 401 still ends the session (`read()`).
async function decideSaved(ctx: Context) {
  const pending = ctx.moved;
  ctx.moved = null;
  if (pending === null) {
    return;
  }
  const label = WORKFLOW_LABELS[pending.status];
  if (shows(ctx.view(), pending.card.id)) {
    ctx.report(`${pending.card.display_id} moved to ${label}.`, "");
    return;
  }
  let task: ApiResult<unknown>;
  const session = ctx.view()?.session ?? null;
  try {
    task = await read(ctx, ctx.generation(), (signal) =>
      inSession(session, () => getTask(pending.card.id, "background", signal)),
    );
  } catch (error) {
    if (error instanceof FilterChanged) {
      ctx.moved = pending; // a view change during the read: the load of the new view decides
    }
    throw error;
  }
  if (task.kind === "signed-out") {
    ctx.signedOut();
    return;
  }
  if (task.kind !== "ok") {
    ctx.report(SAVED_HIDDEN, "");
    return;
  }
  ctx.report(`${pending.card.display_id} moved to ${label}. The board does not show it now.`, "");
  ctx.notes().saved(pending.card);
}

// Round 4: the saved notice when the task read does not permit the link. It names no task.
export const SAVED_HIDDEN = "The move is saved. The board does not show the task now.";
export const REORDER_HIDDEN = "The reorder is saved. The board does not show the task now.";
// Round 5: the move notice before the board or the task read permits the task ID.
export const MOVE_SAVED = "The move is saved.";

// A column answer replaces the column of the board answer it belongs to. The queue keeps the
// answers in order. The identity check is the second line of defence.
function setColumn(ctx: Context, owner: BoardView, page: ColumnPage, items: TaskCard[]) {
  if (ctx.view() !== owner) {
    return;
  }
  const columns = owner.board.columns.map((column) =>
    column.status === page.status
      ? { status: page.status, items, total: page.total, next_cursor: page.next_cursor }
      : column,
  );
  const board = { ...owner.board, columns, done_window: page.done_window ?? owner.board.done_window };
  ctx.apply({ kind: "ok", data: { ...owner, board } });
}

function fetchColumn(
  ctx: Context,
  owner: BoardView,
  status: WorkflowState,
  request: { cursor?: string; limit?: number },
  interaction: Interaction,
) {
  const query = { done: owner.done, order: owner.order, filters: owner.filters, ...request };
  return read(ctx, owner.generation, (signal) =>
    inSession(owner.session, () => getColumn(ctx.projectId, status, query, interaction, signal)),
  );
}

// KX-04: reload the loaded range of one column of the current board answer.
async function reloadColumn(ctx: Context, status: WorkflowState): Promise<ReloadOutcome> {
  const owner = ctx.view();
  if (owner === null) {
    return { kind: "silent" };
  }
  const loaded = columnOf(owner, status)?.items.length ?? 0;
  const fetch = (request: { cursor?: string; limit?: number }) =>
    fetchColumn(ctx, owner, status, request, "background");
  const range = await fetchRange(fetch, loaded);
  if (range.kind === "signed-out") {
    ctx.signedOut();
    return { kind: "silent" };
  }
  if (range.kind === "failed") {
    return range;
  }
  setColumn(ctx, owner, range.page, range.items);
  return { kind: "ok" };
}

async function loadMore(ctx: Context, status: WorkflowState): Promise<void> {
  const owner = ctx.view();
  const column = owner === null ? undefined : columnOf(owner, status);
  if (owner === null || column?.next_cursor == null) {
    return;
  }
  ctx.report("", "");
  const outcome = await fetchColumn(ctx, owner, status, { cursor: column.next_cursor }, "user");
  if (outcome.kind === "signed-out") {
    ctx.signedOut();
  } else if (outcome.kind === "ok") {
    setColumn(ctx, owner, outcome.data, [...column.items, ...outcome.data.items]);
  } else {
    const reason = outcome.kind === "conflict" ? "This column changed." : "More cards did not load.";
    ctx.report("", withReload(reason, await reloadColumn(ctx, status)));
  }
}

// Packet 044: `drop` is the drop position of a drag to another column (KX-04, DEC-27).
async function move(
  ctx: Context,
  card: TaskCard,
  status: WorkflowState,
  drop?: Placement,
): Promise<void> {
  ctx.report("", "");
  const session = currentSession();
  const outcome = await ctx.request(() => moveTask(card, status, ctx.csrfToken(), drop));
  if (outcome.kind === "signed-out") {
    ctx.signedOut();
    return;
  }
  if (outcome.kind === "ok") {
    ctx.report(MOVE_SAVED, ""); // round 5: no task ID before the decision
    ctx.moved = { card, status }; // KX-08: the next load of the current view decides
  }
  // A reload after a write is a refetch, without the marker (SES-01 item 3). Packet 051 round 3:
  // only in the session of the write.
  const reloaded = isCurrentSession(session) ? await followUp(() => load(ctx, "background")) : null;
  if (outcome.kind !== "ok") {
    const problem = outcome.kind === "conflict" ? MOVE_PROBLEMS.get(outcome.problem ?? "") : null;
    const reason = problem ?? MOVE_FAILURES[outcome.kind] ?? "The move failed.";
    ctx.report("", reloaded === "ok" ? `${reason} The board is reloaded.` : reason);
  }
}

async function reorder(ctx: Context, card: TaskCard, placement: Placement, where: string) {
  ctx.report("", "");
  const session = currentSession();
  const outcome = await ctx.request(() => reorderTask(card, placement, ctx.csrfToken()));
  if (outcome.kind === "signed-out") {
    ctx.signedOut();
    return;
  }
  const notice = outcome.kind === "ok" ? `${card.display_id} moved ${where}.` : "";
  if (notice !== "") {
    ctx.report(notice, "");
  }
  // A dropped follow-up read reports as "silent": the reason shows without a reload claim.
  const fresh = isCurrentSession(session);
  const reload: ReloadOutcome = (fresh ? await followUp(() => reloadColumn(ctx, card.status)) : null) ?? {
    kind: "silent",
  };
  if (outcome.kind !== "ok") {
    ctx.report("", withReload(REORDER_FAILURES[outcome.kind] ?? "The reorder failed.", reload));
  } else if (reload.kind === "failed") {
    ctx.report(notice, reload.message);
  } else if (reload.kind === "ok" && !shows(ctx.view(), card.id)) {
    // Packet 044 round 4 (generalising check): the column no longer shows the card, for example
    // after an access change. The notice then names no task.
    ctx.report(REORDER_HIDDEN, "");
  }
}

export function useBoard(
  projectId: string,
  csrfToken: string,
  chosen: Chosen,
  onSignedOut: () => void,
  report: Report,
  notes: BoardNotes,
) {
  const { busy, run } = useSerialQueue();
  const [result, setResult] = useState<ApiResult<BoardView> | null>(null);
  const latest = useRef({ chosen, csrfToken, onSignedOut, report, notes });
  useLayoutEffect(() => {
    latest.current = { chosen, csrfToken, onSignedOut, report, notes };
  });
  // Every member reads the current state when a unit runs, so one context serves every render.
  // The Board remounts for another project or user, so the project stays the same.
  const [ctx] = useState((): Context => {
    const gate: DragGate = { active: false, deferred: false };
    let shown: ApiResult<BoardView> | null = null;
    let mounted = false;
    let generation = 0;
    let reads = new AbortController();
    const context: Context = {
      projectId,
      csrfToken: () => latest.current.csrfToken,
      view: () => (shown?.kind === "ok" ? shown.data : null),
      apply: (next) => {
        shown = next;
        setResult(next);
        if (DENIALS.has(next.kind)) {
          // Round 3 (AC-29): a denial applies at once. It ends the drag (the columns go), drops a
          // deferred load and a pending saved message, and clears the saved notice and link.
          gate.active = false;
          gate.deferred = false;
          context.moved = null;
          latest.current.notes.denied();
        }
      },
      chosen: () => latest.current.chosen,
      generation: () => generation,
      signal: () => reads.signal,
      newView: () => {
        generation += 1;
        reads.abort();
        reads = new AbortController();
      },
      request: async (call) => {
        if (!mounted) {
          throw new BoardClosed();
        }
        const answer = await call();
        if (!mounted) {
          // Review round 6: a 401 ends the session for the whole app, not only for this board
          // (packet 013). The app shell checks that the 401 belongs to the current session.
          if ((answer as { kind?: unknown } | null)?.kind === "signed-out") {
            latest.current.onSignedOut();
          }
          throw new BoardClosed();
        }
        return answer;
      },
      setMounted: (on) => {
        mounted = on;
      },
      signedOut: () => latest.current.onSignedOut(),
      report: (notice, alert) => latest.current.report(notice, alert),
      notes: () => latest.current.notes,
      drag: gate,
      moved: null,
    };
    return context;
  });
  // Every board unit runs in the queue and stops quietly when the board closed.
  const unit = useCallback(
    (work: () => Promise<unknown>) => run(() => work().then(() => undefined, ignoreClosed)),
    [run],
  );
  // Round 3 (RT-02): a background load waits while a drag runs, and runs once after it.
  const background = useCallback(() => {
    if (ctx.drag.active) {
      ctx.drag.deferred = true;
      return Promise.resolve(undefined);
    }
    return unit(() => load(ctx, "background"));
  }, [unit, ctx]);
  const dragState = useCallback(
    (active: boolean) => {
      ctx.drag.active = active;
      if (!active && ctx.drag.deferred) {
        ctx.drag.deferred = false;
        void unit(() => load(ctx, "background"));
      }
    },
    [unit, ctx],
  );
  useBoardLoads(unit, ctx, chosen, background);
  // Review round 6: a write that a child component sends (Create task) also runs in the queue and
  // through `request`. It resolves to null when the board closed, so the caller does nothing more.
  // The raw queue stays inside this hook, so no call site can bypass the guard.
  const guarded = useCallback(
    <T,>(call: () => Promise<T>): Promise<T | null> =>
      run(() => ctx.request(call).catch((error: unknown) => ignoreClosed(error) ?? null)),
    [run, ctx],
  );
  return {
    result,
    busy,
    guarded,
    refresh: (interaction: Interaction) =>
      interaction === "background" ? background() : unit(() => load(ctx, interaction)),
    dragState,
    loadMore: (status: WorkflowState) => unit(() => loadMore(ctx, status)),
    move: (card: TaskCard, status: WorkflowState, drop?: Placement) =>
      unit(() => move(ctx, card, status, drop)),
    reorder: (card: TaskCard, placement: Placement, where: string) =>
      unit(() => reorder(ctx, card, placement, where)),
  };
}

// The automatic loads: the first load (with the mount interaction), each sort, Done scope or
// filter change (a user action) and each window focus (background). Round 4 (Codex finding 2):
// every view change (filter, sort or Done scope) starts a new view generation first, by one rule.
// So an old read changes nothing and never decides the saved notice of the new view.
function useBoardLoads(
  unit: (work: () => Promise<unknown>) => Promise<undefined>,
  ctx: Context,
  chosen: Chosen,
  background: () => Promise<undefined>,
) {
  const mountInteraction = useContext(MountInteraction);
  useEffect(() => {
    ctx.setMounted(true);
    const onFocus = () => void background(); // round 3: deferred while a drag runs
    window.addEventListener("focus", onFocus);
    return () => {
      ctx.setMounted(false);
      window.removeEventListener("focus", onFocus);
    };
  }, [ctx, background]);

  const first = useRef(true);
  const { order, done } = chosen;
  const key = filterKey(chosen.filters);
  const view = `${JSON.stringify(order)}|${done}|${key}`;
  const loadedView = useRef(view);
  useEffect(() => {
    const interaction = first.current ? mountInteraction() : "user";
    first.current = false;
    if (view !== loadedView.current) {
      loadedView.current = view;
      ctx.newView();
    }
    void unit(() => load(ctx, interaction));
  }, [view, unit, ctx, mountInteraction]);
}
