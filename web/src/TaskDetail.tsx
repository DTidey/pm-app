// Packet 019: the task detail page at /tasks/<task_id> (KX-07). The items come in the KX-07 order:
// title and ID, status, project or Operational, responsible team, assignees, description and
// activity. Packet 100: the custom field section comes after the assignees (TaskFields).
//
// Packet 043: the project-link control comes after the facts. It shows only for an actor who can
// perform the operation (KX-07). The server checks every request. The screens only hide what a
// role cannot use.
//
// Packet 030 (RT-01, RT-03, AC-29): the page is live (useLiveTask). An open editor keeps its draft
// and shows "Changed by <name>" (TaskEditForm). When the user can no longer read the task, the
// page purges it, and an open editor closes with a notice that names no task.
//
// Packet 082 (KX-07, spec 065 section b): the Discussion section comes after the description and
// before the activity (TaskDiscussion). A purge unmounts it with every unsaved comment draft.
//
// Packet 157 (D-06, AC-14): the status shows "Archived", "Project archived" or both. The archive
// and restore control comes after the project-link control (TaskArchive).
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type OnSignedOut, type ApiResult, type Me, canWrite } from "./api";
import { ArchiveLabels } from "./ArchiveLabels";
import { pageQuery, parseFilters } from "./boardFilters";
import { parseOrder } from "./boardSort";
import { WORKFLOW_LABELS } from "./labels";
import { Link } from "./Link";
import { StatusBadge } from "./StatusBadge";
import { useLiveClient } from "./liveContext";
import {
  type Navigate,
  PROJECTS_PATH,
  type ReturnState,
  boardReturn,
  parseRoute,
  projectPath,
  rememberTaskOpening,
  taskOpening,
  teamBoardPath,
  teamBoardReturn,
} from "./route";
import { TaskActivity } from "./TaskActivity";
import { TaskArchive } from "./TaskArchive";
import { TaskAssignees } from "./TaskAssignees";
import { TaskDiscussion } from "./TaskDiscussion";
import { type TaskDetail as Task, effectivelyArchived } from "./taskApi";
import { TaskEditForm } from "./TaskEditForm";
import { TaskFields, fieldsChanging } from "./TaskFields";
import { TaskProjectLink } from "./TaskProjectLink";
import { useChangePoll } from "./useChangePoll";
import { useLiveTask } from "./useLiveTask";
import { type TaskPage, useTaskPage } from "./useTaskPage";

// Packet 030 (RT-03 exceptions, AC-29 rule 3): the notices name no task, because the user can
// possibly no longer read it.
export const TASK_GONE = "This task is no longer available.";
export const EDITOR_CLOSED = `${TASK_GONE} The editor closed and its unsaved text was discarded.`;

interface TaskDetailProps {
  taskId: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

// KX-07 and KX-11: "Back to board" restores the sort of the board that opened the task. The
// history state holds the sort keys only, and they pass the board's own parser again.
// Packet 024: also the filter keys. The board entry gets the same state, so the board restores
// its text term from page memory (KX-07).
// Packet 043 (round 2): the state is validated against the project of the task at the first
// load of the page (`opening`), so a project-link move or a detachment still returns to the
// board that opened the task, with its filters.
// Packet 076 (KX-07): a task that a team board opened goes back to that team board, with its sort
// and filter keys. The keys pass the team board parser again.
// Packet 079 (KX-07 usable position): Back to board carries the position key of the board visit,
// so the board restores its loaded pages and scroll position from the session-bound store.
function keyOf(state: { position?: string }): { position?: string } {
  return state.position === undefined ? {} : { position: state.position };
}

function teamBackLink(): { to: string; label: string; state: ReturnState } | null {
  const state = teamBoardReturn();
  if (state === null) {
    return null;
  }
  const board = teamBoardPath(state.teamId);
  if (parseRoute(board).name !== "team-board") {
    return null;
  }
  const query = pageQuery(parseOrder(state.query), parseFilters(state.query, "team"));
  const to = query === "" ? board : `${board}?${query}`;
  return { to, label: "Back to board", state: { teamId: state.teamId, query, ...keyOf(state) } };
}

// Packet 076 round 5 (AC-02, AT-41): a task read that answers 404 or 403 shows no team board
// link. The team ID and the filter IDs of the history state then stay off the page.
// Round 6: `denied` is true unless the confirmed role can open team boards and the newest task
// answer is ok. A denied reload counts, also while the page keeps the earlier ok task.
function backLink(
  task: Task | null,
  opening: string | null | undefined,
  denied = false,
): { to: string; label: string; state?: ReturnState } {
  const team = denied ? null : teamBackLink();
  if (team !== null) {
    return team;
  }
  const state = boardReturn();
  const projectId = state != null && state.projectId === opening ? opening : task?.project?.id;
  if (projectId == null) {
    return { to: PROJECTS_PATH, label: "All projects" };
  }
  const board = projectPath(projectId);
  if (state?.projectId !== projectId) {
    return { to: board, label: "Back to board" };
  }
  const query = pageQuery(parseOrder(state.query), parseFilters(state.query));
  const to = query === "" ? board : `${board}?${query}`;
  return { to, label: "Back to board", state: { projectId, query, ...keyOf(state) } };
}

function loadMessage(result: ApiResult<Task>): string {
  return result.kind === "not-found"
    ? "This task was not found."
    : "The task could not be loaded. Try again later.";
}

export function TaskDetail({ taskId, me, navigate, onSignedOut }: TaskDetailProps) {
  // Round 3 (AC-29 rule 3): every purge (subscription.closed, a not_found error, a not-found
  // answer) runs `purged`. It drops the live window and replaces the notice and the alert of
  // earlier actions with the text that names no task. The editor check below adds EDITOR_CLOSED.
  const purged = useRef<() => void>(() => undefined);
  const onPurge = useCallback(() => purged.current(), []);
  const page = useTaskPage(taskId, onSignedOut, onPurge);
  const [editing, setEditing] = useState(false);
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  // The token can rotate while the page is open, so each write reads it when it starts.
  const token = useRef(me.csrf_token);
  useLayoutEffect(() => {
    token.current = me.csrf_token;
  });
  const csrfToken = () => token.current;
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
  };
  const task = page.task?.kind === "ok" ? page.task.data : null;
  // Packet 030 (RT-03 exceptions): a purge or a not-found reload removes the task. An open editor
  // then closes, and its draft goes with it. Set in render, so no frame shows the editor without
  // its task.
  if (editing && task === null) {
    setEditing(false);
    report(EDITOR_CLOSED, "");
  }
  // Packet 117: while a field change runs, read again until it ends (a failed change sends no
  // live frame). The new value comes with the read that shows the end.
  useChangePoll(task !== null && fieldsChanging(task), () => page.reload("background"));
  const dropWindow = useLiveTask(
    useLiveClient(),
    taskId,
    { reload: () => void page.reload("background"), purge: page.purge },
    task !== null,
  );
  useLayoutEffect(() => {
    purged.current = () => {
      dropWindow();
      // Round 3 hand fix: the not-found reload after subscription.closed purges again. It keeps
      // the editor notice, so a screen reader does not miss it.
      setNotice((current) => (current === EDITOR_CLOSED ? current : TASK_GONE));
      setAlert("");
    };
  }, [dropWindow]);
  // The project of the task at the first load: the board that can have opened this page. Round
  // 3: it lives in the history entry too, so a remount after a move reads the first value.
  const [opening, setOpening] = useState<string | null | undefined>(() => taskOpening(taskId));
  if (opening === undefined && task !== null) {
    setOpening(task.project?.id ?? null);
  }
  useEffect(() => {
    if (opening !== undefined && taskOpening(taskId) !== opening) {
      rememberTaskOpening(taskId, opening);
    }
  }, [opening, taskId]);
  const writer = canWrite(me.role);
  // Packet 157 (AT-27.18, LIF-02): an effectively archived task offers Archive or Restore only.
  const editable = writer && task !== null && !effectivelyArchived(task);
  const back = backLink(task, opening, !writer || page.latestTask !== "ok");

  return (
    <section aria-labelledby="task-heading">
      <p>
        <Link to={back.to} navigate={navigate} state={back.state}>
          {back.label}
        </Link>
      </p>
      {task === null && <h2 id="task-heading">Task</h2>}
      {page.task === null && <p>Loading.</p>}
      {page.task !== null && page.task.kind !== "ok" && page.task.kind !== "signed-out" && (
        <p role="alert">{loadMessage(page.task)}</p>
      )}
      {task !== null && (
        <>
          <h2 id="task-heading">
            {task.title} ({task.display_id})
          </h2>
          {/* Packet 064: the facts side panel and the main panel. The DOM order stays as before, so
              the reading and Tab order do not change. Only the grid places the facts on the right. */}
          <div className="task-layout">
            <div className="panel task-side">
              <dl className="task-facts">
                <dt>Status</dt>
                <dd>
                  <StatusBadge status={task.status}>{WORKFLOW_LABELS[task.status]}</StatusBadge>
                  <ArchiveLabels labels={task.archive_labels} />
                </dd>
                <dt>Project</dt>
                <dd>{task.project === null ? "Operational" : `${task.project.name} (${task.project.display_id})`}</dd>
                <dt>Responsible team</dt>
                <dd>{task.team.name}</dd>
              </dl>
              {editable && (
                <TaskProjectLink
                  task={task}
                  busy={page.busy}
                  csrfToken={csrfToken}
                  request={page.request}
                  write={page.write}
                  lose={page.lose}
                  report={report}
                />
              )}
              {writer && (
                <TaskArchive
                  task={task}
                  busy={page.busy}
                  csrfToken={csrfToken}
                  write={page.write}
                  reload={() => void page.reload("background")}
                  report={report}
                />
              )}
              <TaskAssignees
                task={task}
                writer={editable}
                busy={page.busy}
                csrfToken={csrfToken}
                request={page.request}
                write={page.write}
                report={report}
              />
              <TaskFields
                task={task}
                writer={editable}
                busy={page.busy}
                csrfToken={csrfToken}
                request={page.request}
                write={page.write}
                report={report}
              />
            </div>
            <TaskMain
              task={task}
              me={me}
              page={page}
              csrfToken={csrfToken}
              editing={editing}
              setEditing={setEditing}
              report={report}
            />
          </div>
        </>
      )}
      {page.reloadFailed && (
        <p role="alert">The task did not reload. Your unsaved text is kept. Try again later.</p>
      )}
      <p role="status">{notice}</p>
      {alert !== "" && <p role="alert">{alert}</p>}
      {task !== null && (
        <TaskActivity activity={page.activity} onMore={() => void page.loadMoreActivity()} />
      )}
    </section>
  );
}

// Packet 105 (spec 063 item 3, KX-09): Edit gives the focus to the Title field of the editor. When
// the editor closes after Save or Cancel, Edit gets the focus back. A purge closes the editor with
// no focus move (packet 030), and focus that the user moved to another control stays.
function useEditorFocus(editing: boolean) {
  const editButton = useRef<HTMLButtonElement>(null);
  const wasEditing = useRef(false);
  useEffect(() => {
    const active = document.activeElement;
    const lost = active === null || active === document.body;
    if (editing) {
      document.getElementById("edit-title")?.focus();
    } else if (wasEditing.current && lost) {
      editButton.current?.focus();
    }
    wasEditing.current = editing;
  }, [editing]);
  return editButton;
}

interface TaskMainProps {
  task: Task;
  me: Me;
  page: TaskPage;
  csrfToken: () => string;
  editing: boolean;
  setEditing: (editing: boolean) => void;
  report: (notice: string, alert: string) => void;
}

// The main panel in the KX-07 order: the description, its editor, then the discussion (packet
// 082, moved out of TaskDetail in round 2 with no change of behaviour).
function TaskMain({ task, me, page, csrfToken, editing, setEditing, report }: TaskMainProps) {
  const writer = canWrite(me.role) && !effectivelyArchived(task);
  const { reload } = page;
  const reloadPage = useCallback(() => void reload("background"), [reload]);
  const editButton = useEditorFocus(editing);
  return (
    <div className="panel task-main">
      <section aria-labelledby="description-heading">
        <h3 id="description-heading">Description</h3>
        <p className="task-description">{task.description ?? "No description."}</p>
      </section>
      {writer && !editing && (
        <Button
          variant="outline"
          type="button"
          ref={editButton}
          // Packet 105 (spec 063 item 1): inactive, not disabled, so it can take the focus back
          aria-disabled={page.busy || undefined}
          onClick={() => {
            if (page.busy) {
              return;
            }
            report("", "");
            setEditing(true);
          }}
        >
          Edit
        </Button>
      )}
      {writer && editing && (
        <TaskEditForm
          task={task}
          busy={page.busy}
          csrfToken={csrfToken}
          request={page.request}
          write={page.write}
          onDone={(message) => {
            setEditing(false);
            report(message, "");
          }}
          onCancel={() => setEditing(false)}
        />
      )}
      <TaskDiscussion
        key={task.id}
        task={task}
        me={me}
        busy={page.busy}
        csrfToken={csrfToken}
        request={page.request}
        write={page.write}
        reloadPage={reloadPage}
      />
    </div>
  );
}
