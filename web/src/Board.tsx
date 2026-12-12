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
import { useState } from "react";

import { type ApiResult, type Me, canWrite } from "./api";
import type { BoardColumn as Column, DoneScope, DoneWindow, Placement, TaskCard } from "./boardApi";
import { BoardColumn } from "./BoardColumn";
import { useBoardDrag } from "./boardDrag";
import { BoardFilterBar } from "./BoardFilterBar";
import { type BoardFilters, isFiltered, pageQuery, parseFilters } from "./boardFilters";
import { type BoardOrder, isSorted, parseOrder } from "./boardSort";
import { DoneWindowNote } from "./DoneWindowNote";
import type { WorkflowState } from "./labels";
import { Link } from "./Link";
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
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
    setHidden(null);
  };
  const chosen = { order, done, filters };
  // Round 3 (AC-29): a denied board read clears the saved notice, its task ID and the link.
  const notes: BoardNotes = {
    saved: setHidden,
    denied: () => {
      setNotice("");
      setHidden(null);
    },
  };
  const board = useBoard(projectId, me.csrf_token, chosen, onSignedOut, report, notes);
  const options = useFilterOptions(projectId, board.guarded, filtersOpen, onSignedOut);
  const { result, busy } = board;
  const shown = result?.kind === "ok" ? result.data : null;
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

  const onCreated = (task: CreatedTask) => {
    setFormOpen(false);
    report(`Task ${task.display_id} created.`, "");
    void board.refresh("background");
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
          <h2 id="board-heading">Board</h2>
          <p>Loading.</p>
        </>
      )}
      {result !== null && <BoardHeader result={result} />}
      {result !== null && result.kind !== "signed-out" && (
        <div className="actions">
          {writer && result.kind === "ok" && !formOpen && (
            <button type="button" onClick={() => setFormOpen(true)}>
              Create task
            </button>
          )}
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              report("", "");
              void board.refresh("user");
            }}
          >
            Refresh
          </button>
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
          busy={busy}
          onCancel={(reason) => report(reason, "")}
          onDragState={board.dragState}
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

interface BoardColumnsProps {
  shown: BoardView;
  busy: boolean;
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
function BoardColumns(props: BoardColumnsProps) {
  const { shown, busy, onMove, onReorder, onLoadMore, onDoneScope, navigate, returnTo } = props;
  const columns: Column[] = shown.board.columns;
  const { onCancel, onDragState } = props;
  const drag = useBoardDrag(columns, { onMove, onReorder, onCancel, onDragState }, busy);
  const filtered = isFiltered(shown.filters);
  const doneWindow: DoneWindow = shown.board.done_window;
  return (
    <div className="board">
      {columns.map((column) => (
        <BoardColumn
          key={column.status}
          column={column}
          filtered={filtered}
          moving={busy}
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
        <h2 id="board-heading">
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
      <h2 id="board-heading">Board</h2>
      <p role="alert">{message}</p>
    </>
  );
}
