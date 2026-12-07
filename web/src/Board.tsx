// Packet 013: the project board (KB-01, KX-01, KX-05) with Create task and Move to (KX-08).
// Packet 017: manual reorder (KX-10), Sort by in the page address (KX-11) and Load more (KX-04).
//
// Nothing on the board changes before the server answers. Review round 3: `useBoard` runs every
// board request in one queue, one at a time. While it is busy, Refresh, Move to, Load more, drag
// and the reorder actions are disabled, so a user never acts on cards that a pending request will
// replace. Sort by, the Done scope and window focus queue a load.
import { useState } from "react";

import { type ApiResult, type Me, canWrite } from "./api";
import type { BoardColumn as Column, DoneScope, DoneWindow, Placement, TaskCard } from "./boardApi";
import { BoardColumn } from "./BoardColumn";
import { type BoardOrder, isSorted, orderQuery, parseOrder } from "./boardSort";
import { DoneWindowNote } from "./DoneWindowNote";
import type { WorkflowState } from "./labels";
import { Link } from "./Link";
import { type BoardReturn, type Navigate, PROJECTS_PATH, replaceQuery } from "./route";
import { SortControl } from "./SortControl";
import { type CreatedTask, TaskForm } from "./TaskForm";
import { type BoardView, useBoard } from "./useBoard";

interface BoardProps {
  projectId: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
}

export function Board({ projectId, me, navigate, onSignedOut }: BoardProps) {
  const [done, setDone] = useState<DoneScope>("recent");
  // KX-11: the sort comes from the page address, so a reload keeps it.
  const [order, setOrder] = useState<BoardOrder>(() => parseOrder(window.location.search));
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
  };
  const board = useBoard(projectId, me.csrf_token, { order, done }, onSignedOut, report);
  const { result, busy } = board;
  const shown = result?.kind === "ok" ? result.data : null;
  const writer = canWrite(me.role);
  const changeOrder = (next: BoardOrder) => {
    replaceQuery(orderQuery(next));
    report("", "");
    setOrder(next);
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
      <p role="status">{notice}</p>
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
          onMove={writer ? (card, status) => void board.move(card, status) : undefined}
          onReorder={
            // KX-11: only on cards loaded in manual order, and not while a sort is chosen
            writer && !isSorted(order) && !isSorted(shown.order)
              ? (card, placement, where) => void board.reorder(card, placement, where)
              : undefined
          }
          onLoadMore={(status) => void board.loadMore(status)}
          onDoneScope={setDone}
          navigate={navigate}
          returnTo={{ projectId, query: orderQuery(order) }}
        />
      )}
    </section>
  );
}

interface BoardColumnsProps {
  shown: BoardView;
  busy: boolean;
  onMove?: (card: TaskCard, status: WorkflowState) => void;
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
  const doneWindow: DoneWindow = shown.board.done_window;
  return (
    <div className="board">
      {columns.map((column) => (
        <BoardColumn
          key={column.status}
          column={column}
          moving={busy}
          onMove={onMove}
          onReorder={onReorder}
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
  const message =
    result.kind === "forbidden"
      ? "You do not have access to this board."
      : result.kind === "not-found"
        ? "This project was not found."
        : "The board could not be loaded. Try Refresh.";
  return (
    <>
      <h2 id="board-heading">Board</h2>
      <p role="alert">{message}</p>
    </>
  );
}
