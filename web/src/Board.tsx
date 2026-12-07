// Packet 013: the project board (KB-01, KX-01, KX-05) with Create task and Move to (KX-08).
// Packet 017: manual reorder (KX-10), Sort by in the page address (KX-11) and Load more (KX-04).
//
// Nothing on the board changes before the server answers. After every write, and after every
// failed move, the board reloads from the server (KX-08 failure rule, D-05). A reorder reloads
// its column.
import { useCallback, useState } from "react";

import { type ApiResult, type Interaction, type Me, canWrite } from "./api";
import {
  type BoardColumn as Column,
  type DoneScope,
  type DoneWindow,
  type Placement,
  type ProjectBoard,
  type TaskCard,
  getBoard,
  getColumn,
} from "./boardApi";
import { BoardColumn } from "./BoardColumn";
import { type BoardOrder, isSorted, orderQuery, parseOrder } from "./boardSort";
import { DoneWindowNote } from "./DoneWindowNote";
import type { WorkflowState } from "./labels";
import { Link } from "./Link";
import { type Navigate, PROJECTS_PATH, replaceQuery } from "./route";
import { SortControl } from "./SortControl";
import { type CreatedTask, TaskForm } from "./TaskForm";
import { useApiData } from "./useApiData";
import { type FetchColumn, useColumnPages } from "./useColumnPages";
import { useMoveTask } from "./useMoveTask";
import { useReorderTask } from "./useReorderTask";

// A board answer with the order and the Done scope of its request.
interface ShownBoard {
  board: ProjectBoard;
  order: BoardOrder;
  done: DoneScope;
}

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
  // Review round 2: each board answer keeps the order and the Done scope it was loaded with. The
  // reorder gate and the column requests use them, not the newest choice, which can still load.
  const load = useCallback(
    async (interaction: Interaction): Promise<ApiResult<ShownBoard>> => {
      const answer = await getBoard(projectId, done, order, interaction);
      return answer.kind === "ok" ? { kind: "ok", data: { board: answer.data, order, done } } : answer;
    },
    [projectId, done, order],
  );
  const { result, reload } = useApiData(load, onSignedOut);
  const shown = result?.kind === "ok" ? result.data : null;
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
  };
  const { moving, move } = useMoveTask(me.csrf_token, reload, onSignedOut, report);
  // A cursor is bound to the sort and the Done scope of its board answer (ARCHITECTURE.md 5.3).
  const fetchColumn: FetchColumn = (status, request, interaction) =>
    getColumn(
      projectId,
      status,
      { done: shown?.done ?? done, order: shown?.order ?? order, ...request },
      interaction,
    );
  const pages = useColumnPages(
    shown?.board ?? null,
    fetchColumn,
    onSignedOut,
    report,
  );
  const { reordering, reorder } = useReorderTask(
    me.csrf_token,
    pages.reloadColumn,
    onSignedOut,
    report,
  );
  const writer = canWrite(me.role);
  const changeOrder = (next: BoardOrder) => {
    replaceQuery(orderQuery(next));
    report("", "");
    setOrder(next);
  };

  const onCreated = (task: CreatedTask) => {
    setFormOpen(false);
    report(`Task ${task.display_id} created.`, "");
    void reload("background");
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
            onClick={() => {
              report("", "");
              void reload("user");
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
          onCreated={onCreated}
          onCancel={() => setFormOpen(false)}
          onSignedOut={onSignedOut}
        />
      )}
      {shown !== null && (
        <BoardColumns
          columns={pages.columns}
          doneWindow={pages.doneWindow ?? shown.board.done_window}
          moving={moving || reordering}
          onMove={writer ? (card, status) => void move(card, status) : undefined}
          onReorder={
            // KX-11: only on cards that were loaded in manual order, and not while a sort is chosen
            writer && !isSorted(order) && !isSorted(shown.order)
              ? (card, placement, where) => void reorder(card, placement, where)
              : undefined
          }
          loading={pages.loading}
          onLoadMore={(status) => void pages.loadMore(status)}
          onDoneScope={setDone}
        />
      )}
    </section>
  );
}

interface BoardColumnsProps {
  columns: Column[];
  // Review round 1 (KX-05): the Done window of the newest Done column answer.
  doneWindow: DoneWindow;
  moving: boolean;
  onMove?: (card: TaskCard, status: WorkflowState) => void;
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  loading: WorkflowState | null;
  onLoadMore: (status: WorkflowState) => void;
  onDoneScope: (scope: DoneScope) => void;
}

// KX-01: the four columns in the order of the server answer (To Do, In Progress, Blocked, Done).
function BoardColumns(props: BoardColumnsProps) {
  const { columns, doneWindow, moving, onMove, onReorder, loading, onLoadMore, onDoneScope } =
    props;
  return (
    <div className="board">
      {columns.map((column) => (
        <BoardColumn
          key={column.status}
          column={column}
          moving={moving}
          onMove={onMove}
          onReorder={onReorder}
          loadingMore={loading !== null}
          onLoadMore={() => onLoadMore(column.status)}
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
function BoardHeader({ result }: { result: ApiResult<ShownBoard> }) {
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
