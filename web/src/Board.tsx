// Packet 013: the project board (KB-01, KX-01, KX-05) with Create task and Move to (KX-08).
//
// Nothing on the board changes before the server answers. After every write, and after every
// failed move, the board reloads from the server (KX-08 failure rule, D-05).
import { useCallback, useState } from "react";

import { type ApiResult, type Interaction, type Me, canWrite } from "./api";
import { type DoneScope, type ProjectBoard, type TaskCard, getBoard } from "./boardApi";
import { BoardColumn } from "./BoardColumn";
import { DoneWindowNote } from "./DoneWindowNote";
import type { WorkflowState } from "./labels";
import { Link } from "./Link";
import { type Navigate, PROJECTS_PATH } from "./route";
import { type CreatedTask, TaskForm } from "./TaskForm";
import { useApiData } from "./useApiData";
import { useMoveTask } from "./useMoveTask";

interface BoardProps {
  projectId: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
}

export function Board({ projectId, me, navigate, onSignedOut }: BoardProps) {
  const [done, setDone] = useState<DoneScope>("recent");
  const load = useCallback(
    (interaction: Interaction) => getBoard(projectId, done, interaction),
    [projectId, done],
  );
  const { result, reload } = useApiData(load, onSignedOut);
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
  };
  const { moving, move } = useMoveTask(me.csrf_token, reload, onSignedOut, report);
  const writer = canWrite(me.role);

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
      {result?.kind === "ok" && (
        <BoardColumns
          board={result.data}
          moving={moving}
          onMove={writer ? (card, status) => void move(card, status) : undefined}
          onDoneScope={setDone}
        />
      )}
    </section>
  );
}

interface BoardColumnsProps {
  board: ProjectBoard;
  moving: boolean;
  onMove?: (card: TaskCard, status: WorkflowState) => void;
  onDoneScope: (scope: DoneScope) => void;
}

// KX-01: the four columns in the order of the server answer (To Do, In Progress, Blocked, Done).
function BoardColumns({ board, moving, onMove, onDoneScope }: BoardColumnsProps) {
  return (
    <div className="board">
      {board.columns.map((column) => (
        <BoardColumn
          key={column.status}
          column={column}
          moving={moving}
          onMove={onMove}
          footer={
            column.status === "done" && (
              <DoneWindowNote window={board.done_window} onChange={onDoneScope} />
            )
          }
        />
      ))}
    </div>
  );
}

// KX-01: the page title and the scope label. KX-09: a failed load and denied access give
// different messages.
function BoardHeader({ result }: { result: ApiResult<ProjectBoard> }) {
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind === "ok") {
    const { project } = result.data;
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
