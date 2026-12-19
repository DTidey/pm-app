// Packet 013: the project board (KB-01, KX-01, KX-05) with Create task and Move to (KX-08).
// Packet 017: manual reorder (KX-10), Sort by in the page address (KX-11) and Load more (KX-04).
//
// Nothing on the board changes before the server answers. Review round 3: `useBoard` runs every
// board request in one queue, one at a time. While it is busy, Refresh, Move to, Load more, drag
// and the reorder actions are disabled, so a user never acts on cards that a pending request will
// replace. Sort by, the Done scope and window focus queue a load.
//
// Packet 024: the board filters (KX-03). The address holds the filter keys, and the text stays in
// page memory (KX-07). A filter change drops the requests of the old filter (useBoard).
//
// Packet 044: a drag to another column moves the card with a drop position (KX-04, DEC-27). It
// goes through the same queue as Move to.
//
// Packet 047: the narrow view (KX-09). Below the board breakpoint, a labelled column selector with
// counts chooses the one column that the board shows. The create form takes focus when it opens,
// and Create task gets it back when the form closes.
//
// Packet 029: the live board (RT-01, RT-02, RT-07). useLiveBoard subscribes to the board topic
// and queues the column reloads in the useBoard() queue. The indicator shows Live or Reconnecting.
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type Me, type SessionHandle, canWrite, isCurrentSession } from "./api";
import type { BoardColumn as Column, DoneScope, DoneWindow, Placement, TaskCard } from "./boardApi";
import { BoardColumn } from "./BoardColumn";
import { LOST_DRAG, useBoardDrag } from "./boardDrag";
import { BoardFilterBar } from "./BoardFilterBar";
import { readColumn, saveColumn } from "./columnChoice";
import { ColumnSelector } from "./ColumnSelector";
import { type BoardFilters, isFiltered, pageQuery, parseFilters } from "./boardFilters";
import { type BoardOrder, isSorted, parseOrder } from "./boardSort";
import { DoneWindowNote } from "./DoneWindowNote";
import type { WorkflowState } from "./labels";
import { Link } from "./Link";
import { useLiveClient } from "./liveContext";
import { LiveIndicator } from "./LiveIndicator";
import {
  type BoardReturn,
  type Navigate,
  PROJECTS_PATH,
  boardReturn,
  markBoardEntry,
  replaceQuery,
  taskPath,
} from "./route";
import { SortControl } from "./SortControl";
import { type CreatedTask, TaskForm } from "./TaskForm";
import { type BoardNotes, type BoardView, useBoard } from "./useBoard";
import { useFilterOptions } from "./useFilterOptions";
import { useLiveBoard } from "./useLiveBoard";
import { useNarrowView } from "./useNarrowView";

// Packet 024 (KX-07): the text term of each project board, in page memory only. The app shell
// owns it for the signed-in user, so sign-out and an account switch drop it.
export type TextMemory = Map<string, string>;

interface BoardProps {
  projectId: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
  textMemory?: TextMemory;
}

// The filters of the address. The text comes back only on a return from the task page: "Back to
// board" or the browser Back button. Both arrive on an entry with this project's board state.
function initialFilters(projectId: string, memory: TextMemory): BoardFilters {
  const filters = parseFilters(window.location.search);
  const text = boardReturn()?.projectId === projectId ? (memory.get(projectId) ?? "") : "";
  if (text === "") {
    memory.delete(projectId);
  }
  return { ...filters, text };
}

export function Board({ projectId, me, navigate, onSignedOut, textMemory }: BoardProps) {
  const [done, setDone] = useState<DoneScope>("recent");
  // KX-11: the sort comes from the page address, so a reload keeps it.
  const [order, setOrder] = useState<BoardOrder>(() => parseOrder(window.location.search));
  const [memory] = useState<TextMemory>(() => textMemory ?? new Map());
  const [filters, setFilters] = useState<BoardFilters>(() => initialFilters(projectId, memory));
  // The controls open at once when the address names people or teams, so the summary has names.
  const [filtersOpen, setFiltersOpen] = useState(
    () => filters.assignment === "people" || filters.teams.length > 0,
  );
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  // Packet 044 round 2 (KX-08): a moved card that the reloaded board does not show.
  const [hidden, setHidden] = useState<TaskCard | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  // Round 3 (finding 8): a live purge closes the form without the focus restoration of Cancel.
  const purging = useRef(false);
  const { createButton, refreshButton } = useCreateFocus(formOpen, purging);
  // KX-09: the column of the narrow view. It survives a reload and every board load.
  // Round 2 (AT-108): only the account of the confirmed session reads and writes it.
  const [column, setColumn] = useState<WorkflowState>(() => readColumn(projectId, me.id));
  const narrow = useNarrowView();
  const chooseColumn = (status: WorkflowState) => {
    saveColumn(projectId, me.id, status);
    setColumn(status);
  };
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
    setHidden(null);
  };
  const chosen = { order, done, filters };
  // Round 3 (AC-29): a denied board read clears the saved notice, its task ID and the link.
  const notes: BoardNotes = {
    saved: setHidden,
    // Round 4 (finding 4, AC-29): a denied board read (403 or 404) also closes the create form,
    // with no focus move, and drops the filter options, as a live purge does. The denial message
    // stays. `filterOptions` exists when a read answers.
    denied: () => {
      setNotice("");
      setHidden(null);
      purging.current = formOpen;
      setFormOpen(false);
      filterOptions.reset();
    },
  };
  const board = useBoard(projectId, me.csrf_token, chosen, onSignedOut, report, notes);
  // Round 2 (finding 3): the options load only for a board that the user can read: an ok answer,
  // or an unknown filter reference. After a purge, they load again only when such an answer is back.
  const readable = board.result?.kind === "ok" || board.result?.kind === "invalid-reference";
  const optionsWanted = filtersOpen && readable;
  const filterOptions = useFilterOptions(projectId, board.guarded, optionsWanted, onSignedOut);
  const options = filterOptions.options;
  const { result, busy, working } = board;
  const shown = result?.kind === "ok" ? result.data : null;
  const client = useLiveClient();
  // Packet 029 round 2 (finding 3, AC-29 rule 3): the purge also closes the create form, with the
  // project notes that it read, and drops the loaded filter options.
  const liveActions = {
    ...board,
    purge: () => {
      purging.current = formOpen;
      setFormOpen(false);
      filterOptions.reset();
      board.purge();
    },
  };
  const live = useLiveBoard(client, projectId, liveActions, shown !== null);
  const dragState = useLostDragNotice(result, board.dragState, setNotice);
  const writer = canWrite(me.role);
  const changeOrder = (next: BoardOrder) => {
    replaceQuery(pageQuery(next, filters));
    report("", "");
    setOrder(next);
  };
  const changeFilters = (next: BoardFilters) => {
    replaceQuery(pageQuery(order, next));
    if (next.text.trim() === "") {
      memory.delete(projectId);
    } else {
      memory.set(projectId, next.text);
    }
    report("", "");
    setFilters(next);
  };
  // KX-07: the task page gets the sort and the filter keys. This board entry gets them too, so
  // the browser Back button is a return.
  const returnTo: BoardReturn = { projectId, query: pageQuery(order, filters) };
  const openTask: Navigate = (path, state) => {
    markBoardEntry(returnTo);
    navigate(path, state);
  };

  const onCreated = (task: CreatedTask, session: SessionHandle | null) => {
    setFormOpen(false);
    report(`Task ${task.display_id} created.`, "");
    // Packet 051 round 3: the follow-up read only in the session of the write.
    if (isCurrentSession(session)) {
      void board.refresh("background");
    }
  };

  return (
    <section aria-labelledby="board-heading">
      <p>
        <Link to={PROJECTS_PATH} navigate={navigate}>
          All projects
        </Link>
      </p>
      {result === null && (
        <>
          <h2 id="board-heading" tabIndex={-1}>Board</h2>
          <p>Loading.</p>
        </>
      )}
      {result !== null && <BoardHeader result={result} />}
      {client !== null && shown !== null && (
        <LiveIndicator live={live} updatedAt={board.updatedAt} />
      )}
      {result !== null && result.kind !== "signed-out" && (
        <div className="actions">
          {writer && result.kind === "ok" && !formOpen && (
            <Button type="button" ref={createButton} onClick={() => setFormOpen(true)}>
              Create task
            </Button>
          )}
          <Button
            variant="outline"
            type="button"
            ref={refreshButton}
            disabled={busy}
            aria-disabled={working || undefined}
            onClick={() => {
              if (working) {
                return; // round 2 (finding 7): background work keeps the focus, the action waits
              }
              report("", "");
              void board.refresh("user");
            }}
          >
            Refresh
          </Button>
          {result.kind === "ok" && <SortControl order={order} onChange={changeOrder} />}
        </div>
      )}
      {result !== null && result.kind !== "signed-out" && (
        <BoardFilterBar
          filters={filters}
          onChange={changeFilters}
          options={options}
          open={filtersOpen}
          onToggle={() => setFiltersOpen((open) => !open)}
        />
      )}
      <p role="status">{notice}</p>
      {hidden !== null && (
        <p className="saved-link">
          <Link to={taskPath(hidden.id)} navigate={openTask} state={returnTo}>
            Open {hidden.display_id}
          </Link>
        </p>
      )}
      {alert !== "" && <p role="alert">{alert}</p>}
      {/* The form stays mounted while a refresh fails, so a pending create keeps its text. */}
      {writer && formOpen && (
        <TaskForm
          projectId={projectId}
          csrfToken={me.csrf_token}
          run={board.guarded}
          onCreated={onCreated}
          onCancel={() => setFormOpen(false)}
          onSignedOut={onSignedOut}
        />
      )}
      {shown !== null && (
        <BoardColumns
          shown={shown}
          narrow={narrow ? { chosen: column, onChoose: chooseColumn } : null}
          busy={busy}
          working={working}
          onCancel={(reason) => report(reason, "")}
          onDragState={dragState}
          onMove={writer ? (card, status, drop) => void board.move(card, status, drop) : undefined}
          onReorder={
            // KX-11: only on cards loaded in manual order, and not while a sort is chosen
            writer && !isSorted(order) && !isSorted(shown.order)
              ? (card, placement, where) => void board.reorder(card, placement, where)
              : undefined
          }
          onLoadMore={(status) => void board.loadMore(status)}
          onDoneScope={setDone}
          navigate={openTask}
          returnTo={returnTo}
        />
      )}
    </section>
  );
}

// The answers that remove the columns and keep their own notice rule: a denial clears the notice
// (round 3 of packet 044), and a sign-out shows no board.
const DENIED: ReadonlySet<ApiResult<BoardView>["kind"]> = new Set([
  "forbidden",
  "not-found",
  "signed-out",
]);

// Packet 047 round 3 (AC10): a failed read removes the columns during a drag. The drag hook then
// ends the drag in its unmount cleanup and cannot say why. The board stays, so it shows the
// lost-drag notice. The failure alert stays, and the deferred load runs once (useBoard).
function useLostDragNotice(
  result: ApiResult<BoardView> | null,
  dragState: (active: boolean) => void,
  setNotice: (notice: string) => void,
): (active: boolean) => void {
  const active = useRef(false);
  const gone = useRef(false);
  gone.current = result !== null && result.kind !== "ok" && !DENIED.has(result.kind);
  return (next: boolean) => {
    if (!next && active.current && gone.current) {
      setNotice(LOST_DRAG);
    }
    active.current = next;
    dragState(next);
  };
}

// The create form opens in place of Create task. Focus goes to its title field, and back to
// Create task when the form closes (KX-09). Round 2: after a failed load, Create task is gone, so
// focus goes to Refresh. While a load runs, Refresh is disabled, so focus goes to the board
// heading. Focus never falls to the page body.
function useCreateFocus(formOpen: boolean, purging: { current: boolean }) {
  const createButton = useRef<HTMLButtonElement>(null);
  const refreshButton = useRef<HTMLButtonElement>(null);
  const wasOpen = useRef(false);
  // Round 3: the Create task button that got focus at the close. A failed reload can remove it.
  const held = useRef<HTMLButtonElement | null>(null);
  useEffect(() => {
    held.current = null;
    if (purging.current && !formOpen) {
      // Round 3 (finding 8): no focus move for a live purge (AC10).
      purging.current = false;
      wasOpen.current = false;
      return;
    }
    if (formOpen) {
      document.getElementById("task-title")?.focus();
    } else if (wasOpen.current && focusInFormOrBody()) {
      held.current = createButton.current;
      focusAfterForm([createButton.current, refreshButton.current]);
    }
    wasOpen.current = formOpen;
  }, [formOpen, purging]);
  // Round 3: when that button goes away with the focus, focus goes on to Refresh or the heading.
  // Focus that the user moved elsewhere stays.
  useEffect(() => {
    const button = held.current;
    if (button === null || button.isConnected) {
      return;
    }
    held.current = null;
    const active = document.activeElement;
    if (active === null || active === document.body || active === button) {
      focusAfterForm([refreshButton.current]);
    }
  });
  return { createButton, refreshButton };
}

// Round 4: the form has gone, so focus that was in it is now on the body. Focus that the user
// moved to another control during the save stays there.
function focusInFormOrBody(): boolean {
  const active = document.activeElement;
  return active === null || active === document.body;
}

// The first enabled button, or the board heading. Never the page body.
function focusAfterForm(buttons: (HTMLButtonElement | null)[]) {
  const target = buttons.find((button) => button !== null && !button.disabled);
  (target ?? document.getElementById("board-heading"))?.focus();
}

interface NarrowView {
  chosen: WorkflowState;
  onChoose: (status: WorkflowState) => void;
}

interface BoardColumnsProps {
  shown: BoardView;
  // KX-09: on a narrow viewport, the column selector and the one chosen column.
  narrow: NarrowView | null;
  busy: boolean;
  // Packet 029 round 2 (finding 7): background work. No drag starts, and the controls stay
  // focusable but ignore the action.
  working: boolean;
  onCancel: (reason: string) => void;
  onDragState: (active: boolean) => void;
  onMove?: (card: TaskCard, status: WorkflowState, drop?: Placement) => void;
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  onLoadMore: (status: WorkflowState) => void;
  onDoneScope: (scope: DoneScope) => void;
  navigate: Navigate;
  returnTo: BoardReturn;
}

// KX-01: the four columns in the order of the server answer (To Do, In Progress, Blocked, Done).
// KX-09: a narrow viewport shows the selector and only the chosen column, never four squeezed.
function BoardColumns(props: BoardColumnsProps) {
  const { shown, busy, working, onMove, onReorder, onLoadMore, onDoneScope, navigate, returnTo } =
    props;
  const columns: Column[] = shown.board.columns;
  const { onCancel, onDragState, narrow } = props;
  const visible =
    narrow === null ? columns : columns.filter((column) => column.status === narrow.chosen);
  // Round 2: a layout change or a load that removes the dragged card ends the drag.
  const view = { visible, layout: narrow === null ? "wide" : `narrow:${narrow.chosen}` };
  const drag = useBoardDrag(columns, { onMove, onReorder, onCancel, onDragState }, working, view);
  const filtered = isFiltered(shown.filters);
  const doneWindow: DoneWindow = shown.board.done_window;
  return (
    <>
      {narrow !== null && (
        <ColumnSelector columns={columns} chosen={narrow.chosen} onChoose={narrow.onChoose} />
      )}
      <div className={narrow === null ? "board" : "board board-narrow"}>
        {visible.map((column) => (
          <BoardColumn
            key={column.status}
            column={column}
            filtered={filtered}
            moving={busy}
            held={working && !busy}
            onMove={onMove}
            onReorder={onReorder}
            drag={drag}
            loadingMore={busy}
            onLoadMore={() => onLoadMore(column.status)}
            navigate={navigate}
            returnTo={returnTo}
            footer={
              column.status === "done" && (
                <DoneWindowNote window={doneWindow} onChange={onDoneScope} />
              )
            }
          />
        ))}
      </div>
    </>
  );
}

// KX-01: the page title and the scope label. KX-09: a failed load and denied access give
// different messages.
function BoardHeader({ result }: { result: ApiResult<BoardView> }) {
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind === "ok") {
    const { project } = result.data.board;
    return (
      <>
        <h2 id="board-heading" tabIndex={-1}>
          {project.name} ({project.display_id})
        </h2>
        <p>Work you can access</p>
      </>
    );
  }
  const messages: Partial<Record<ApiResult<BoardView>["kind"], string>> = {
    forbidden: "You do not have access to this board.",
    "not-found": "This project was not found.",
    // Packet 024: a team or a person in the filter is not available (any more).
    "invalid-reference": "A filter is not available. Clear filters to see the board.",
  };
  const message = messages[result.kind] ?? "The board could not be loaded. Try Refresh.";
  return (
    <>
      <h2 id="board-heading" tabIndex={-1}>Board</h2>
      <p role="alert">{message}</p>
    </>
  );
}
