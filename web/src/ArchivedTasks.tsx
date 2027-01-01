// Packet 167 (I4-13, spec 147 section e, DEC-62.6): the archived task list of a project or a team
// (D-04 "Browse archived work", D-06 Archived only). The server decides every row (AC-02, AC-17,
// AC-21). Each row links to the read-only archived task page and shows its D-06 labels.
//
// Restore (AC-14, LIF-02, LIF-03): only a row with its own archive flag that the reader can
// restore offers it. The control reuses the task restore write with the scope revision of the row
// (CON-01). Each answer reads the list again, so a restored task leaves it.
import { useCallback, useState } from "react";

import { Button } from "@/components/ui/button";

import type { Me, OnSignedOut } from "./api";
import { type ArchiveEntry, type ArchivedTask, getArchivedTasks } from "./archiveViewsApi";
import { ArchiveLabels } from "./ArchiveLabels";
import { Link } from "./Link";
import { type Navigate, projectOverviewPath, taskPath, teamBoardPath } from "./route";
import { StatusBadge } from "./StatusBadge";
import { TableScroll } from "./TableScroll";
import { changeArchive } from "./taskApi";
import { type ListSignal, type PageLoad, usePagedList } from "./usePagedList";

export const RESTORE_MESSAGES = {
  conflict: "This task changed. The list is shown again. Check it and try again.",
  unchanged: "The task is not archived any more. The list is shown again.",
  denied: "You cannot restore this task.",
  retry: "The server is busy. Nothing changed. Try again.",
  failed: "The restore failed. Nothing changed. Try again later.",
};

interface ArchivedTasksProps {
  entry: ArchiveEntry;
  id: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

const SIGNAL: ListSignal = { withdrawn: false };

export function ArchivedTasks({ entry, id, me, navigate, onSignedOut }: ArchivedTasksProps) {
  const [refreshes, setRefreshes] = useState(0);
  const load = useCallback<PageLoad<ArchivedTask>>(
    (cursor, interaction) => getArchivedTasks(entry, id, cursor, interaction),
    [entry, id],
  );
  const list = usePagedList({ load, noun: "archived tasks", active: true, signal: SIGNAL, refreshes, onSignedOut });
  const restore = useRestore(me, onSignedOut, list.read);
  return (
    <section aria-labelledby="archived-heading">
      <p>
        {entry === "projects" ? (
          <Link to={projectOverviewPath(id)} navigate={navigate}>
            Project overview
          </Link>
        ) : (
          <Link to={teamBoardPath(id)} navigate={navigate}>
            Team board
          </Link>
        )}
      </p>
      <h2 id="archived-heading">Archived tasks</h2>
      <p>Tasks with their own archive flag, tasks of an archived project, or both.</p>
      <div className="actions">
        <Button variant="outline" type="button" onClick={() => setRefreshes((count) => count + 1)}>
          Refresh
        </Button>
      </div>
      <p role="status">{restore.notice}</p>
      {restore.alert !== "" && <p role="alert">{restore.alert}</p>}
      {list.problem !== "" && <p role="alert">{list.problem}</p>}
      {list.shown === null && list.problem === "" && <p>Loading.</p>}
      {list.shown !== null && (
        <ArchivedTable
          items={list.shown.items}
          entry={entry}
          pending={restore.pending}
          onRestore={(task) => void restore.run(task)}
          navigate={navigate}
        />
      )}
      {list.shown !== null && list.shown.cursor !== null && (
        <Button variant="outline" type="button" className="load-more" disabled={list.loadingMore} onClick={() => void list.more()}>
          Load more
        </Button>
      )}
    </section>
  );
}

// The restore control state: the rows in flight, the saved notice and the refusal message.
function useRestore(me: Me, onSignedOut: OnSignedOut, reread: () => void) {
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set());
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  const mark = (taskId: string, on: boolean) =>
    setPending((current) => {
      const next = new Set(current);
      if (on) {
        next.add(taskId);
      } else {
        next.delete(taskId);
      }
      return next;
    });
  const run = async (task: ArchivedTask) => {
    if (pending.has(task.id)) {
      return;
    }
    mark(task.id, true);
    setNotice("");
    setAlert("");
    const result = await changeArchive(task.id, task.scope_revision, false, me.csrf_token);
    mark(task.id, false);
    if (result.kind === "signed-out") {
      onSignedOut(result.reason);
      return;
    }
    if (result.kind === "ok") {
      setNotice(`${task.display_id} restored.`);
    } else {
      setAlert(refusal(result.kind, result.kind === "failed" && result.retry === true));
    }
    if (result.kind !== "failed") {
      reread();
    }
  };
  return { pending, notice, alert, run };
}

function refusal(kind: string, retry: boolean): string {
  if (kind === "conflict") {
    return RESTORE_MESSAGES.conflict;
  }
  if (kind === "archive-unchanged") {
    return RESTORE_MESSAGES.unchanged;
  }
  if (kind === "forbidden" || kind === "not-found") {
    return RESTORE_MESSAGES.denied;
  }
  return retry ? RESTORE_MESSAGES.retry : RESTORE_MESSAGES.failed;
}

interface TableProps {
  items: ArchivedTask[];
  entry: ArchiveEntry;
  pending: ReadonlySet<string>;
  onRestore: (task: ArchivedTask) => void;
  navigate: Navigate;
}

function ArchivedTable({ items, entry, pending, onRestore, navigate }: TableProps) {
  if (items.length === 0) {
    return <p>No archived tasks.</p>;
  }
  return (
    <TableScroll label="Archived tasks table">
      <table>
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Title</th>
            <th scope="col">Status</th>
            <th scope="col">{entry === "projects" ? "Team" : "Project"}</th>
            <th scope="col">Archive</th>
            <th scope="col">Action</th>
          </tr>
        </thead>
        <tbody>
          {items.map((task) => (
            <tr key={task.id}>
              <td className="text-muted-foreground">{task.display_id}</td>
              <td>
                <Link to={taskPath(task.id)} navigate={navigate}>
                  {task.title}
                </Link>
              </td>
              <td>
                <StatusBadge status={task.status} />
              </td>
              <td>{entry === "projects" ? task.team.name : (task.project?.name ?? "Operational")}</td>
              <td>
                <ArchiveLabels labels={task.archive_labels} />
              </td>
              <td>
                <RestoreControl task={task} pending={pending.has(task.id)} onRestore={onRestore} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

// LIF-02: a task archived only through its project has no own flag to restore. The row says why.
function RestoreControl({ task, pending, onRestore }: { task: ArchivedTask; pending: boolean; onRestore: (task: ArchivedTask) => void }) {
  if (!task.can_restore) {
    return <span className="text-muted-foreground">{task.archive_labels.includes("archived") ? "Not allowed" : "Restore the project"}</span>;
  }
  return (
    <Button
      variant="outline"
      size="sm"
      type="button"
      aria-label={`Restore ${task.display_id}`}
      aria-disabled={pending || undefined}
      onClick={() => {
        if (!pending) {
          onRestore(task);
        }
      }}
    >
      {pending ? "Restoring" : "Restore"}
    </Button>
  );
}
