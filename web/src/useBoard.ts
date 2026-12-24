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
//
// Packet 076: the same queue reads a team board (`BoardTarget`). The rules stay the same for both
// boards. The project board requests do not change.
//
// Packet 079 (KX-07 usable position, DEC-47.17): on Back to board, every full load of the return
// view loads each column up to the count that the user had loaded. The board applies the extended
// answer once, so the page does not shrink and grow again. A view change ends the restore.
import {
  startTransition,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { flushSync } from "react-dom";

import {
  type OnSignedOut,
  type ApiResult,
  type Interaction,
  type SessionEnd,
  type SessionHandle,
  currentSession,
  inSession,
  isCurrentSession,
} from "./api";
import {
  type AnyBoard,
  type BoardTarget,
  type ColumnPage,
  type DoneScope,
  type Placement,
  type TaskCard,
  getBoard,
  getColumn,
  moveTask,
  reorderTask,
} from "./boardApi";
import { LOST_DRAG } from "./boardDrag";
import { type BoardFilters, filterKey, isFiltered } from "./boardFilters";
import type { BoardOrder } from "./boardSort";
import { type Denial, type ReloadOutcome, fetchRange, withReload } from "./columnRange";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";
import { getTask } from "./taskApi";
import { MountInteraction } from "./useApiData";

// A board answer with the order, the Done scope and the filters of its request. Column pages
// replace its columns and its Done window (KX-05). `generation` is the filter generation of the
// request (packet 024).
export interface BoardView {
  board: AnyBoard;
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
  // Packet 029 round 3 (finding 5): a live full load that waits for the drop, with its token.
  deferredLive: Token | null;
}

// Packet 029 round 3 (findings 1 and 5): the generations of a queued or deferred unit. `access`:
// the access generation of the board. A purge and a session end add 1.
// `epoch`: the connection generation of a live unit. A unit whose generations changed does not
// start, and its continuations change nothing.
interface Token {
  access: number;
  epoch?: number;
  // Round 4 (finding 7): the view (filter) generation of a queued column unit.
  view?: number;
}
// Packet 029 (RT-02): the live reloads of the board. `epoch`: the connection generation. A close
// of the connection adds 1, and a unit of an older epoch does nothing (round 2, finding 4).
// `queued`: columns with a reload unit in the queue that has not started. `held`: columns and
// departed task IDs that wait for the drop of a drag. `left`: the tasks of `task.left_board`
// frames. `departed`: the cards that left a reloaded column in the current batch, with that
// column, or null for a `task.left_board` frame. `batch`: the columns reloaded in the batch.
interface LiveReloads {
  epoch: number;
  queued: Set<WorkflowState>;
  held: Set<WorkflowState>;
  heldLeft: Set<string>;
  left: Set<string>;
  departed: Map<string, WorkflowState | null>;
  batch: Set<WorkflowState>;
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

// Packet 079 (KX-07): the loaded counts of a return to the board, and the call after the first
// load that applied them. `generation` is the view of the return.
export interface Restore {
  counts: Partial<Record<WorkflowState, number>>;
  onRestored: () => void;
}
interface ActiveRestore extends Restore {
  generation: number;
  done: boolean;
}

// What a unit of the queue needs. Each function reads the current state when it runs.
interface Context {
  target: BoardTarget;
  // Review round 4: read when each write starts. A focus check can rotate the token.
  csrfToken: () => string;
  view: () => BoardView | null;
  apply: (next: ApiResult<BoardView>) => void;
  // Packet 091: apply and render at once (flushSync). A column answer and every answer that
  // removes board data use it, so neither waits behind the held render. Only a caller after an
  // await uses it, because flushSync must not run inside a React effect.
  paint: (next: ApiResult<BoardView>) => void;
  // Packet 029 (AC-29): remove the board answer from memory.
  clear: () => void;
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
  signedOut: OnSignedOut;
  report: Report;
  notes: () => BoardNotes;
  drag: DragGate;
  // Round 3 (KX-08): a saved move waits here until a load of the current view decides.
  moved: { card: TaskCard; status: WorkflowState } | null;
  live: LiveReloads;
  // Packet 079 (KX-07): the counts of the return view, or null.
  restore: ActiveRestore | null;
  // Round 3: the access generation, the token of the running unit and the session mark of the
  // board. `fresh()` is false while a stale unit runs: its reports and links change nothing.
  access: number;
  running: Token | null;
  fresh: () => boolean;
  // Packet 105 (KX-07, UX-01): the end of the pending state of a card write. The state ends when
  // the board reports the result: the saved notice, or the failure alert after the reload.
  settle: (cardId: string) => void;
}

function stale(ctx: Context, token: Token): boolean {
  return (
    token.access !== ctx.access ||
    (token.epoch !== undefined && token.epoch !== ctx.live.epoch) ||
    (token.view !== undefined && token.view !== ctx.generation())
  );
}

type Run = <T>(work: () => Promise<T>, background?: boolean) => Promise<T>;

// The one rule of the board: every board request runs in this queue, one at a time, in the order
// it was started. A unit starts at once when the queue is idle, and after the unit before it
// otherwise. `busy` is true while a unit of a user action runs or waits. Packet 029 round 2
// (finding 7): `working` is also true while a background unit (a focus load, a live reload, a
// reconnect load) runs or waits. Background work never disables a control, so a focused control
// keeps the focus. Its handler ignores the action instead. Review round 6: the queue is private
// to this module. Every caller goes through the guarded units of `useBoard`.
function useSerialQueue(): { busy: boolean; working: boolean; run: Run } {
  const tail = useRef<Promise<unknown>>(Promise.resolve());
  const count = useRef(0);
  const userCount = useRef(0);
  // Packet 091: `working` changes only when the queue starts or ends its work. The start of
  // background work shows it in a transition. That render touches every card (the held controls),
  // so it must not hold back the answer of the unit or the paint of a live change. The end renders
  // at once, as before, so the controls and the drag are back as soon as the work ends. An action
  // before the transition renders queues after the unit, as an action in the 300 ms window does.
  const [working, setWorking] = useState(false);
  const [userPending, setUserPending] = useState(0);

  const run = useCallback(<T,>(work: () => Promise<T>, background = false): Promise<T> => {
    const idle = count.current === 0;
    count.current += 1;
    if (idle && background) {
      startTransition(() => setWorking(true));
    } else if (idle) {
      setWorking(true);
    }
    if (!background) {
      userCount.current += 1;
      setUserPending(userCount.current);
    }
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
      if (count.current === 0) {
        setWorking(false);
      }
      if (!background) {
        userCount.current -= 1;
        setUserPending(userCount.current);
      }
    });
    return result;
  }, []);

  return { busy: userPending > 0, working, run };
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

// Round 8 (finding 1): an answer that is dropped as stale still reports its 401 to the app shell.
function forwardSignedOut(answer: unknown, signedOut: OnSignedOut): void {
  const signed = answer as { kind?: unknown; reason?: unknown } | null;
  if (signed?.kind === "signed-out") {
    signedOut(signed.reason === "session_changed" ? "session_changed" : "unauthenticated");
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
      ctx.signedOut(answer.reason);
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
    inSession(session, () => getBoard(ctx.target, done, order, interaction, filters, signal)),
  );
  if (answer.kind === "signed-out") {
    ctx.signedOut(answer.reason);
  }
  if (answer.kind !== "ok") {
    ctx.paint(answer);
    return answer.kind;
  }
  const loaded: BoardView = { board: answer.data, order, done, filters, generation, session };
  const restore = ctx.restore?.generation === generation ? ctx.restore : null;
  const extended = restore === null ? { kind: "ok" as const, view: loaded } : await extend(ctx, loaded, restore);
  if (extended.kind !== "ok") {
    ctx.paint(extended.kind === "signed-out" ? extended : { kind: extended.kind });
    return extended.kind;
  }
  ctx.apply({ kind: "ok", data: extended.view });
  if (restore !== null && !restore.done) {
    restore.done = true;
    restore.onRestored();
  }
  if (extended.alert !== undefined) {
    ctx.report("", extended.alert);
  }
  await decideSaved(ctx);
  return "ok";
}

type Extended =
  | { kind: "ok"; view: BoardView; alert?: string }
  | { kind: "signed-out"; reason: SessionEnd }
  | { kind: Denial };

// Packet 079 (KX-07, KX-04): each column of the answer that holds fewer cards than the return
// count reads its first `count` cards again: `limit` up to 200, then the next pages (fetchRange).
// The server decides every page. A count of 0 or a count within the first page sends no column
// request, so no request has `limit=0`. A column that fails keeps its first page and an alert.
async function extend(ctx: Context, view: BoardView, restore: ActiveRestore): Promise<Extended> {
  let board = view.board;
  let alert: string | undefined;
  for (const column of view.board.columns) {
    const count = restore.counts[column.status] ?? 0;
    if (count <= column.items.length || column.next_cursor === null) {
      continue;
    }
    const range = await fetchRange(
      (request) => fetchColumn(ctx, view, column.status, request, "background"),
      count,
    );
    if (range.kind === "signed-out") {
      ctx.signedOut(range.reason);
      return range;
    }
    if (range.kind === "failed") {
      if (range.denied !== undefined) {
        return { kind: range.denied };
      }
      alert = range.message;
      continue;
    }
    const page = range.page;
    const columns = board.columns.map((each) =>
      each.status === page.status
        ? { status: page.status, items: range.items, total: page.total, next_cursor: page.next_cursor }
        : each,
    );
    // Packet 100: a column page also carries the card fields of the board (packet 102).
    board = { ...board, columns, done_window: page.done_window ?? board.done_window, ...cardFieldsOf(page) };
  }
  return { kind: "ok", view: { ...view, board }, alert };
}

// Packet 100 (CF-06): the card fields of a column page, which can be newer than those of the
// board answer after a card field change (`column.changed {fields}`, packet 102).
function cardFieldsOf(page: ColumnPage): { card_fields?: ColumnPage["card_fields"] } {
  return page.card_fields === undefined ? {} : { card_fields: page.card_fields };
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
    ctx.signedOut(task.reason);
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

// Packet 091: a card of the answer that is equal to the shown card keeps the shown object, so the
// memoised card (BoardCard.tsx) does not render again. The answer still decides every card.
export function keepEqual(shown: TaskCard[], items: TaskCard[]): TaskCard[] {
  const before = new Map(shown.map((card) => [card.id, card]));
  return items.map((card) => {
    const old = before.get(card.id);
    return old !== undefined && JSON.stringify(old) === JSON.stringify(card) ? old : card;
  });
}

// A column answer replaces the column of the board answer it belongs to. The queue keeps the
// answers in order. The identity check is the second line of defence. Packet 091: `now` renders
// the answer at once (flushSync). A default update waits behind the transition of `working`
// (useSerialQueue), and a live change must not wait for that render. Only a caller after an
// await sets it, so flushSync never runs inside a React effect.
function setColumn(
  ctx: Context,
  owner: BoardView,
  page: ColumnPage,
  answer: TaskCard[],
  now = false,
) {
  if (ctx.view() !== owner) {
    return;
  }
  const items = keepEqual(columnOf(owner, page.status)?.items ?? [], answer);
  const columns = owner.board.columns.map((column) =>
    column.status === page.status
      ? { status: page.status, items, total: page.total, next_cursor: page.next_cursor }
      : column,
  );
  const board = {
    ...owner.board,
    columns,
    done_window: page.done_window ?? owner.board.done_window,
    ...cardFieldsOf(page),
  };
  const next: ApiResult<BoardView> = { kind: "ok", data: { ...owner, board } };
  if (now) {
    ctx.paint(next);
  } else {
    ctx.apply(next);
  }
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
    inSession(owner.session, () => getColumn(ctx.target, status, query, interaction, signal)),
  );
}

// KX-04: reload the loaded range of one column of the current board answer. Packet 029 round 2
// (finding 6): a live reload passes the range that it measured before it removed a departed card.
async function reloadColumn(
  ctx: Context,
  status: WorkflowState,
  range?: number,
): Promise<ReloadOutcome> {
  const owner = ctx.view();
  if (owner === null) {
    return { kind: "silent" };
  }
  const loaded = range ?? columnOf(owner, status)?.items.length ?? 0;
  const fetch = (request: { cursor?: string; limit?: number }) =>
    fetchColumn(ctx, owner, status, request, "background");
  const answer = await fetchRange(fetch, loaded);
  if (answer.kind === "signed-out") {
    ctx.signedOut(answer.reason);
    return { kind: "silent" };
  }
  if (answer.kind === "failed") {
    if (answer.denied !== undefined) {
      // Round 9 (wider check): every column reload of the current board, also after Load more
      // and a reorder, treats a 403 or 404 as a board denial, as a live reload does (round 5).
      ctx.paint({ kind: answer.denied });
    } else if (answer.rejected === true && ctx.target.kind === "team") {
      // Packet 076 round 3: a refused team board filter goes to the board's invalid-filter state.
      // The board then loads its choices again and drops the refused value (Board.tsx).
      ctx.paint({ kind: "invalid-reference" });
    }
    return answer;
  }
  setColumn(ctx, owner, answer.page, answer.items, true);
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
    ctx.signedOut(outcome.reason);
  } else if (outcome.kind === "ok") {
    setColumn(ctx, owner, outcome.data, [...column.items, ...outcome.data.items]);
  } else if (outcome.kind === "forbidden" || outcome.kind === "not-found") {
    ctx.paint({ kind: outcome.kind }); // round 9 (wider check): a board denial, as above
  } else if (outcome.kind === "invalid-reference" && ctx.target.kind === "team") {
    // Packet 076 round 3: Load more with a refused team board filter. No retry with the same
    // filter: the board goes to its invalid-filter state, as a board read does.
    ctx.paint({ kind: "invalid-reference" });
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
  const outcome = await ctx.request(() => moveTask(card, status, ctx.csrfToken(), drop, ctx.target.kind));
  if (!ctx.fresh()) {
    return; // round 3 (finding 1): an access change during the write. Nothing more of this card
  }
  if (outcome.kind === "signed-out") {
    ctx.signedOut(outcome.reason);
    return;
  }
  if (outcome.kind === "ok") {
    ctx.report(MOVE_SAVED, ""); // round 5: no task ID before the decision
    ctx.settle(card.id);
    ctx.moved = { card, status }; // KX-08: the next load of the current view decides
  }
  // A reload after a write is a refetch, without the marker (SES-01 item 3). Packet 051 round 3:
  // only in the session of the write.
  const reloaded = isCurrentSession(session) ? await followUp(() => load(ctx, "background")) : null;
  if (outcome.kind !== "ok") {
    const problem = outcome.kind === "conflict" ? MOVE_PROBLEMS.get(outcome.problem ?? "") : null;
    const reason = problem ?? MOVE_FAILURES[outcome.kind] ?? "The move failed.";
    ctx.report("", reloaded === "ok" ? `${reason} The board is reloaded.` : reason);
    ctx.settle(card.id); // packet 105: the failure state replaces the pending state
  }
}

async function reorder(ctx: Context, card: TaskCard, placement: Placement, where: string) {
  ctx.report("", "");
  const session = currentSession();
  const outcome = await ctx.request(() => reorderTask(card, placement, ctx.csrfToken(), ctx.target.kind));
  if (!ctx.fresh()) {
    return; // round 3 (finding 1): no announcement of a card after an access change
  }
  if (outcome.kind === "signed-out") {
    ctx.signedOut(outcome.reason);
    return;
  }
  const notice = outcome.kind === "ok" ? `${card.display_id} moved ${where}.` : "";
  if (notice !== "") {
    ctx.report(notice, "");
    ctx.settle(card.id);
  }
  // A dropped follow-up read reports as "silent": the reason shows without a reload claim.
  const fresh = isCurrentSession(session);
  const reload: ReloadOutcome = (fresh ? await followUp(() => reloadColumn(ctx, card.status)) : null) ?? {
    kind: "silent",
  };
  if (outcome.kind !== "ok") {
    ctx.report("", withReload(REORDER_FAILURES[outcome.kind] ?? "The reorder failed.", reload));
    ctx.settle(card.id);
  } else if (reload.kind === "failed") {
    ctx.report(notice, reload.message);
  } else if (reload.kind === "ok" && !shows(ctx.view(), card.id)) {
    // Packet 044 round 4 (generalising check): the column no longer shows the card, for example
    // after an access change. The notice then names no task.
    ctx.report(REORDER_HIDDEN, "");
  }
}

// Packet 029 (RT-02): the departure notice. It names no task: the task can be one that the user
// can no longer read (AC-29 rule 3).
export function departureNotice(count: number, filtered: boolean): string {
  if (filtered) {
    return count === 1
      ? "A task no longer matches the filters and left the board."
      : `${count} tasks no longer match the filters and left the board.`;
  }
  return count === 1 ? "A task left this board." : `${count} tasks left this board.`;
}
export const PURGED = "The board is loading again.";

// Packet 029: remove the cards of `task.left_board` frames from one column before its reload.
function removeLeft(ctx: Context, status: WorkflowState) {
  const owner = ctx.view();
  const column = owner === null ? undefined : columnOf(owner, status);
  if (owner === null || column === undefined) {
    return;
  }
  const items = column.items.filter((item) => !ctx.live.left.has(item.id));
  if (items.length === column.items.length) {
    return;
  }
  for (const item of column.items) {
    if (ctx.live.left.delete(item.id)) {
      ctx.live.departed.set(item.id, null);
    }
  }
  const removed = column.items.length - items.length;
  const page = { ...column, total: Math.max(0, column.total - removed), done_window: null };
  setColumn(ctx, owner, page, items, true);
}

// Packet 029 round 3 (finding 7): a candidate that the board does not show is checked through
// the paginated API. The task read gives its column now. Then the pages of that column, with the
// filters of the board, show whether it still matches. A denied read means that the card left.
// No answer within the page limit gives no notice: a false "left the board" is the worse error.
const MAX_CHECKED = 10;
const MAX_PAGES = 5;
const CHECK_PAGE = 200;

// Round 9 (Codex items 2 and 3): "stop" ends the batch. A column page that the API denies applies
// the board denial, and a closed connection or a stale unit sends no further lookup.
async function stillMatches(
  ctx: Context,
  view: BoardView,
  id: string,
  alive: () => boolean,
): Promise<boolean | null | "stop"> {
  if (!alive()) {
    return "stop";
  }
  const task = await read(ctx, view.generation, (signal) => getTask(id, "background", signal));
  if (task.kind === "signed-out") {
    ctx.signedOut(task.reason);
    return null;
  }
  if (task.kind === "not-found" || task.kind === "forbidden") {
    return false;
  }
  if (task.kind !== "ok") {
    return null;
  }
  let request: { cursor?: string; limit: number } = { limit: CHECK_PAGE };
  for (let pages = 0; pages < MAX_PAGES; pages++) {
    if (!alive()) {
      return "stop";
    }
    const page = await fetchColumn(ctx, view, task.data.status, request, "background");
    if (page.kind === "signed-out") {
      ctx.signedOut(page.reason);
      return null;
    }
    if (!alive()) {
      return "stop"; // round 10: a late answer of a closed connection keeps the new reloads
    }
    if (page.kind === "forbidden" || page.kind === "not-found") {
      // The column read checks the project access, as a live reload does (round 5). The task read
      // above keeps its meaning: a denied task left the board (PM-113 A).
      ctx.paint({ kind: page.kind });
      return "stop";
    }
    if (page.kind !== "ok") {
      return null;
    }
    if (page.data.items.some((item) => item.id === id)) {
      return true;
    }
    if (page.data.next_cursor === null) {
      return false;
    }
    request = { cursor: page.data.next_cursor, limit: CHECK_PAGE };
  }
  return null;
}

// The departure notice of a batch. A card of a `task.left_board` frame counts when the board
// does not show it. Any other card counts when the board does not show it and the API confirms
// that it no longer matches (round 3). This covers a filter departure from a paginated column,
// a card pushed after the loaded range and a move whose frames fall in two windows.
async function decideDepartures(ctx: Context, view: BoardView, epoch: number) {
  const alive = () => epoch === ctx.live.epoch && ctx.fresh();
  const candidates = [...ctx.live.departed].filter(([id]) => !shows(view, id));
  ctx.live.departed.clear();
  ctx.live.batch.clear();
  // Round 4 (finding 6): every explicit `task.left_board` counts, outside the bound. The bound
  // of 10 cards applies only to the inferred departures (David, PM-113 A).
  let count = candidates.filter(([, column]) => column === null).length;
  const inferred = candidates.filter(([, column]) => column !== null);
  for (const [id] of inferred.slice(0, MAX_CHECKED)) {
    const matches = await stillMatches(ctx, view, id, alive);
    if (matches === "stop") {
      return;
    }
    if (matches === false) {
      count += 1;
    }
  }
  if (count > 0 && alive()) {
    ctx.report(departureNotice(count, isFiltered(view.filters)), "");
  }
}

function noteDeparted(ctx: Context, status: WorkflowState, ids: string[]) {
  for (const id of ids) {
    if (!ctx.live.departed.has(id)) {
      ctx.live.departed.set(id, status);
    }
  }
}

// Packet 029 (RT-02, spec 025 section b): one live reload of one column. It reads the view, the
// filters, the sort and the Done scope when it starts (reloadColumn). It is a background request,
// without the marker (SES-01 item 3). Round 2 (finding 4): a unit of a closed connection does
// nothing. Finding 6: it reloads the range that it measured before it removed a departed card.
async function liveReload(ctx: Context, status: WorkflowState, epoch: number): Promise<void> {
  if (epoch !== ctx.live.epoch) {
    return;
  }
  ctx.live.queued.delete(status);
  // Packet 091 round 2: the unit can start inside a React effect (a drag end). One microtask
  // later, the removal of a departed card can render at once (flushSync), as an answer does.
  await Promise.resolve();
  if (epoch !== ctx.live.epoch || !ctx.fresh()) {
    return;
  }
  const measured = ctx.view();
  const range = measured === null ? 0 : (columnOf(measured, status)?.items.length ?? 0);
  removeLeft(ctx, status);
  const before = ctx.view();
  const items = before === null ? [] : (columnOf(before, status)?.items ?? []);
  const outcome = await reloadColumn(ctx, status, range);
  const after = ctx.view();
  if (epoch !== ctx.live.epoch) {
    return; // the connection closed during the read: its batch is gone
  }
  if (outcome.kind === "ok" && after !== null) {
    ctx.live.batch.add(status);
    const now = new Set((columnOf(after, status)?.items ?? []).map((item) => item.id));
    noteDeparted(ctx, status, items.filter((item) => !now.has(item.id)).map((item) => item.id));
  } else if (outcome.kind === "failed" && outcome.denied !== undefined) {
    // Round 5 (blocker 2, AC-29): a live column reload that the API denies is a board denial.
    // `reloadColumn` applied it: the cards, the project name, the create form and the filter
    // options go, and the denial message shows.
    return;
  } else if (outcome.kind === "failed") {
    ctx.report("", outcome.message);
  }
  if (ctx.live.queued.size > 0 || after === null) {
    return;
  }
  await decideDepartures(ctx, after, epoch);
}

// Packet 029 round 2 (finding 5): the deferred full load after a drag, with the live work that the
// drag held. The cards of the held columns and of the held `task.left_board` frames are the
// departure candidates. The load decides them as one batch.
async function heldLoad(
  ctx: Context,
  held: WorkflowState[],
  heldLeft: string[],
  epoch: number,
): Promise<void> {
  const view = ctx.view();
  const live = epoch === ctx.live.epoch && view !== null;
  if (live) {
    heldLeft.filter((id) => shows(view, id)).forEach((id) => ctx.live.departed.set(id, null));
    for (const status of held) {
      ctx.live.batch.add(status);
      noteDeparted(ctx, status, (columnOf(view, status)?.items ?? []).map((item) => item.id));
    }
  }
  const kind = await load(ctx, "background");
  const after = ctx.view();
  if (live && kind === "ok" && after !== null && epoch === ctx.live.epoch) {
    // Round 9 (Codex item 3): the unit token of a deferred focus refresh has no epoch, so the
    // departure lookups check the captured epoch themselves.
    await decideDepartures(ctx, after, epoch);
  }
}

export function useBoard(
  target: BoardTarget,
  csrfToken: string,
  chosen: Chosen,
  onSignedOut: OnSignedOut,
  report: Report,
  notes: BoardNotes,
  restore?: Restore,
) {
  const { busy, working, run } = useSerialQueue();
  // Packet 105 (KX-07, UX-01): the card of the write that waits for its answer, or null.
  const [pending, setPending] = useState<string | null>(null);
  const [result, setResult] = useState<ApiResult<BoardView> | null>(null);
  // Packet 029 (RT-02, KX-01): the time of the last board or column answer that applied.
  const [updatedAt, setUpdatedAt] = useState<number | null>(null);
  const latest = useRef({ chosen, csrfToken, onSignedOut, report, notes });
  useLayoutEffect(() => {
    latest.current = { chosen, csrfToken, onSignedOut, report, notes };
  });
  // Every member reads the current state when a unit runs, so one context serves every render.
  // The Board remounts for another board or user, so the target stays the same.
  const [ctx] = useState((): Context => {
    const gate: DragGate = { active: false, deferred: false, deferredLive: null };
    let shown: ApiResult<BoardView> | null = null;
    let mounted = false;
    let generation = 0;
    let reads = new AbortController();
    const context: Context = {
      target,
      csrfToken: () => latest.current.csrfToken,
      view: () => (shown?.kind === "ok" ? shown.data : null),
      apply: (next) => {
        shown = next;
        setResult(next);
        if (next.kind === "ok") {
          setUpdatedAt(Date.now());
        }
        if (DENIALS.has(next.kind)) {
          // Round 3 (AC-29): a denial applies at once. It ends the drag (the columns go), drops a
          // deferred load and a pending saved message, and clears the saved notice and link.
          gate.active = false;
          gate.deferred = false;
          gate.deferredLive = null;
          context.moved = null;
          context.restore = null; // packet 079: a denied board restores nothing more
          // Round 8 (finding 3, AC17): the denial ends the queued units, as a purge does. A queued
          // Create does not start, and a write that answers later reports nothing.
          context.access += 1;
          // Round 9 (Codex item 1): the ended units owned the pending live work. It goes too, so
          // a later frame on the same connection queues its column again. The epoch stays.
          const live = context.live;
          [live.queued, live.held, live.heldLeft, live.left, live.batch].forEach((set) => set.clear());
          live.departed.clear();
          latest.current.notes.denied();
        }
      },
      clear: () => {
        shown = null;
        setResult(null);
      },
      paint: (next) => flushSync(() => context.apply(next)),
      chosen: () => latest.current.chosen,
      generation: () => generation,
      signal: () => reads.signal,
      newView: () => {
        generation += 1;
        reads.abort();
        reads = new AbortController();
        context.live.departed.clear();
        context.live.batch.clear();
        context.live.queued.clear(); // round 4 (finding 7): the queued units of the old view go
      },
      request: async (call) => {
        // Round 4 (finding 3): the running unit's token is checked before each request and after
        // each answer, so a live reload of a closed connection applies nothing.
        const runningStale = () => context.running !== null && stale(context, context.running);
        // Round 7 (DEC-48): every request carries the token of its session (packet 051), and the
        // server answers a read of another session with 401 session_changed. The board needs no
        // session gate of its own. A session end clears the token at once, so with no current
        // session a queued unit, also a write with its own token, sends nothing.
        if (!mounted || currentSession() === null || runningStale()) {
          throw new BoardClosed();
        }
        const answer = await call();
        if (!mounted || currentSession() === null || runningStale()) {
          // Review round 6: a 401 ends the session for the whole app, not only for this board
          // (packet 013). The app shell checks that the 401 belongs to the current session.
          // Round 8 (finding 1): also for a stale unit, for example a live reload of a closed
          // connection, before its answer is dropped.
          forwardSignedOut(answer, latest.current.onSignedOut);
          throw new BoardClosed();
        }
        return answer;
      },
      setMounted: (on) => {
        mounted = on;
      },
      signedOut: (reason) => latest.current.onSignedOut(reason),
      report: (notice, alert) => {
        if (context.fresh()) {
          latest.current.report(notice, alert);
        }
      },
      notes: () =>
        context.fresh() ? latest.current.notes : { saved: () => undefined, denied: () => undefined },
      drag: gate,
      moved: null,
      live: {
        epoch: 0,
        queued: new Set(),
        held: new Set(),
        heldLeft: new Set(),
        left: new Set(),
        departed: new Map(),
        batch: new Set(),
      },
      restore: restore === undefined ? null : { ...restore, generation: 0, done: false },
      access: 0,
      running: null,
      fresh: () => context.running === null || !stale(context, context.running),
      settle: (cardId) => setPending((current) => (current === cardId ? null : current)),
    };
    return context;
  });
  // Every board unit runs in the queue and stops quietly when the board closed. A background unit
  // (round 2, finding 7) marks the board `working`, not `busy`.
  // Round 3 (findings 1 and 5): each unit carries the generations of its enqueue. A stale unit
  // does not start.
  const unit = useCallback(
    (work: () => Promise<unknown>, background = false, token: Token = { access: ctx.access }) =>
      run(async () => {
        if (stale(ctx, token)) {
          return undefined;
        }
        ctx.running = token;
        try {
          await work();
        } catch (error) {
          ignoreClosed(error);
        } finally {
          ctx.running = null;
        }
        return undefined;
      }, background),
    [run, ctx],
  );
  // Round 3 (RT-02): a background load waits while a drag runs, and runs once after it.
  const background = useCallback(() => {
    if (ctx.drag.active) {
      ctx.drag.deferred = true;
      return Promise.resolve(undefined);
    }
    return unit(() => load(ctx, "background"), true);
  }, [unit, ctx]);
  // Round 3 (finding 5): the full load after `subscribed`. It belongs to the connection and the
  // access generation of its frame. A drag defers it with that token.
  const liveLoad = useCallback(() => {
    const token: Token = { access: ctx.access, epoch: ctx.live.epoch };
    if (ctx.drag.active) {
      ctx.drag.deferredLive = token;
      return Promise.resolve(undefined);
    }
    return unit(() => load(ctx, "background"), true, token);
  }, [unit, ctx]);
  // Packet 029 (RT-02, DEC-31.4): queue one live reload unit for each column, unless the column
  // already has a unit that has not started. During a drag they wait for the drop (RT-02).
  const liveColumns = useCallback(
    (columns: WorkflowState[], left: string[]) => {
      if (ctx.drag.active) {
        columns.forEach((status) => ctx.live.held.add(status));
        left.forEach((id) => ctx.live.heldLeft.add(id));
        return;
      }
      const view = ctx.view();
      const statuses = new Set(columns);
      for (const id of left) {
        ctx.live.left.add(id);
        const column = view?.board.columns.find((each) => each.items.some((item) => item.id === id));
        if (column !== undefined) {
          statuses.add(column.status);
        } else {
          // Packet 095 (AT-101, watcher 3): the card is on a page that is not loaded. The reload of
          // each column with a next page corrects its total.
          view?.board.columns.filter((each) => each.next_cursor !== null).forEach((each) => statuses.add(each.status));
        }
      }
      const epoch = ctx.live.epoch;
      for (const status of statuses) {
        if (!ctx.live.queued.has(status)) {
          ctx.live.queued.add(status);
          const token: Token = { access: ctx.access, epoch, view: ctx.generation() };
          void unit(() => liveReload(ctx, status, epoch), true, token);
        }
      }
    },
    [unit, ctx],
  );
  // Round 2 (finding 4): the live work of the connection goes, and its queued units do nothing.
  const dropLive = useCallback(() => {
    const live = ctx.live;
    live.epoch += 1;
    [live.queued, live.held, live.heldLeft, live.left, live.batch].forEach((set) => set.clear());
    live.departed.clear();
  }, [ctx]);
  const dragState = useCallback(
    (active: boolean) => {
      ctx.drag.active = active;
      if (active) {
        return;
      }
      const held = [...ctx.live.held];
      const heldLeft = [...ctx.live.heldLeft];
      ctx.live.held.clear();
      ctx.live.heldLeft.clear();
      const live = ctx.drag.deferredLive;
      ctx.drag.deferredLive = null;
      const liveFresh = live !== null && !stale(ctx, live);
      if (ctx.drag.deferred || liveFresh) {
        // The full load reads every column, so the held column reloads add nothing. It decides
        // the departures of the held work (round 2, finding 5). Round 3 (finding 5): a deferred
        // live load of a closed connection or an older access generation does not run.
        const token: Token = ctx.drag.deferred ? { access: ctx.access } : (live as Token);
        ctx.drag.deferred = false;
        const epoch = ctx.live.epoch;
        void unit(() => heldLoad(ctx, held, heldLeft, epoch), true, token);
      } else if (held.length > 0 || heldLeft.length > 0) {
        liveColumns(held, heldLeft);
      }
    },
    [unit, ctx, liveColumns],
  );
  // Packet 029 (AC-29 rules 2-4, AC-27 rule 19): `subscription.closed` and `view.refetch`. Drop
  // every queued, held and deferred reload, stop the queued reads and abort the reads in flight
  // (a new view generation), remove the board answer, then load the board again. A drag in
  // progress ends with the columns.
  const purge = useCallback(() => {
    dropLive();
    const dragging = ctx.drag.active;
    ctx.drag.deferred = false;
    ctx.drag.deferredLive = null;
    ctx.moved = null;
    ctx.access += 1; // round 3 (finding 1): queued actions and their continuations go
    ctx.newView();
    ctx.clear();
    latest.current.notes.denied();
    latest.current.report(dragging ? LOST_DRAG : PURGED, ""); // not a unit: always shown
    void unit(() => load(ctx, "background"), true);
  }, [unit, ctx, dropLive]);
  // Packet 029 (AT-108, AC-29 rule 4): a session end drops every queued reload and stops the
  // queued reads. Nothing is applied and nothing is loaded.
  const dropQueued = useCallback(() => {
    dropLive();
    ctx.drag.deferred = false;
    ctx.drag.deferredLive = null;
    ctx.access += 1;
    ctx.newView();
  }, [ctx, dropLive]);

  useBoardLoads(unit, ctx, chosen, background);
  // Review round 6: a write that a child component sends (Create task) also runs in the queue and
  // through `request`. It resolves to null when the board closed, so the caller does nothing more.
  // The raw queue stays inside this hook, so no call site can bypass the guard.
  // Round 3 (finding 1): a queued create of an older access generation does not start, and its
  // answer after an access change is dropped.
  const guarded = useCallback(
    <T,>(call: () => Promise<T>): Promise<T | null> => {
      const token: Token = { access: ctx.access };
      return run(async () => {
        if (stale(ctx, token)) {
          return null;
        }
        try {
          const answer = await ctx.request(call);
          if (stale(ctx, token)) {
            // Round 8 (finding 1, generalising check): a write of an older access generation
            // drops its answer, but its 401 still ends the session.
            forwardSignedOut(answer, ctx.signedOut);
            return null;
          }
          return answer;
        } catch (error) {
          return ignoreClosed(error) ?? null;
        }
      });
    },
    [run, ctx],
  );
  // Packet 076 round 2: a team board filter read answered 404, so the board is gone (AT-41). The
  // denial applies at once, as the denial of a board read does.
  const deny = useCallback(() => ctx.apply({ kind: "not-found" }), [ctx]);
  // Packet 091 round 2: the same denial from a read after an await (the team board filter reads)
  // renders at once. TaskForm calls `deny` inside an effect, where flushSync must not run.
  const denyNow = useCallback(() => ctx.paint({ kind: "not-found" }), [ctx]);
  return {
    result,
    deny,
    denyNow,
    busy,
    working,
    updatedAt,
    liveColumns,
    purge,
    dropQueued,
    dropLive,
    liveLoad,
    guarded,
    refresh: (interaction: Interaction) =>
      interaction === "background" ? background() : unit(() => load(ctx, interaction)),
    dragState,
    loadMore: (status: WorkflowState) => unit(() => loadMore(ctx, status)),
    // Packet 105: the pending state starts with the input. A unit that stops early ends it too.
    pending,
    move: (card: TaskCard, status: WorkflowState, drop?: Placement) => {
      setPending(card.id);
      return unit(() => move(ctx, card, status, drop)).finally(() => ctx.settle(card.id));
    },
    reorder: (card: TaskCard, placement: Placement, where: string) => {
      setPending(card.id);
      return unit(() => reorder(ctx, card, placement, where)).finally(() => ctx.settle(card.id));
    },
  };
}

// The automatic loads: the first load (with the mount interaction), each sort, Done scope or
// filter change (a user action) and each window focus (background). Round 4 (Codex finding 2):
// every view change (filter, sort or Done scope) starts a new view generation first, by one rule.
// So an old read changes nothing and never decides the saved notice of the new view.
function useBoardLoads(
  unit: (work: () => Promise<unknown>, background?: boolean) => Promise<undefined>,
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
    void unit(() => load(ctx, interaction), interaction === "background");
  }, [view, unit, ctx, mountInteraction]);
}
