// Packet 157 (I4-12a, spec 147 section e): the archive and restore control of the task page.
//
// AC-14, AC-17: a Contributor or administrator who reads the task archives and restores it, in
// every lifecycle state (LIF-03). So the control shows for every writer who reads the task. An
// unarchived task offers Archive, an archived task offers Restore. The server checks every
// request again.
//
// Each action asks for a confirmation in a Dialog. CON-01: the request sends the scope revision
// that the user saw. A conflict shows the current task and keeps the Dialog closed, so the user
// checks the new state first. A retryable 503 keeps the Dialog open with a retry message.
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import type { ApiResult } from "./api";
import { type TaskDetail, changeArchive } from "./taskApi";
import type { Guarded } from "./useTaskPage";

export const ARCHIVE_CONFLICT_MESSAGE =
  "This task changed while you were deciding. The current task is shown. Check it and try again.";
export const ARCHIVE_RETRY_MESSAGE = "The server is busy. Nothing changed. Try again.";
export const ARCHIVE_FAILED_MESSAGE = "The change failed. Nothing changed. Try again later.";

const UNCHANGED = {
  archive: "The task is already archived. The current task is shown.",
  restore: "The task is not archived. The current task is shown.",
};
const SAVED = { archive: "Task archived.", restore: "Task restored." };
const DENIED = {
  archive: "You cannot archive this task.",
  restore: "You cannot restore this task.",
};

type Verb = keyof typeof SAVED;

interface TaskArchiveProps {
  task: TaskDetail;
  busy: boolean;
  csrfToken: () => string;
  write: Guarded;
  reload: () => void;
  report: (notice: string, alert: string) => void;
}

// The message of an answer that closes the Dialog, or null to keep it open.
function closingMessage(result: ApiResult<TaskDetail>, verb: Verb): string | null {
  switch (result.kind) {
    case "conflict":
      return ARCHIVE_CONFLICT_MESSAGE;
    case "archive-unchanged":
      return UNCHANGED[verb];
    case "forbidden":
      return DENIED[verb];
    default:
      return null;
  }
}

function description(task: TaskDetail, verb: Verb): string {
  if (verb === "archive") {
    return `${task.title} (${task.display_id}) leaves its boards. It stays readable, and you can restore it.`;
  }
  const projectArchived = task.archive_labels?.includes("project_archived") ?? false;
  if (projectArchived) {
    return `${task.title} (${task.display_id}) stays off the boards while its project is archived.`;
  }
  return `${task.title} (${task.display_id}) returns to the bottom of its column on its boards.`;
}

export function TaskArchive({ task, busy, csrfToken, write, reload, report }: TaskArchiveProps) {
  const verb: Verb = task.archived ? "restore" : "archive";
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const trigger = useRef<HTMLButtonElement>(null);
  const label = verb === "archive" ? "Archive task" : "Restore task";

  const confirm = async () => {
    setPending(true);
    setError("");
    report("", "");
    const result = await write(() => changeArchive(task.id, task.scope_revision, verb === "archive", csrfToken()));
    setPending(false);
    if (result === null || result.kind === "signed-out") {
      setOpen(false);
      return;
    }
    if (result.kind === "ok") {
      setOpen(false);
      report(SAVED[verb], "");
      return;
    }
    const closing = closingMessage(result, verb);
    if (closing !== null) {
      setOpen(false);
      if (result.kind === "archive-unchanged") {
        reload();
      }
      report("", closing);
      return;
    }
    setError(result.kind === "failed" && result.retry === true ? ARCHIVE_RETRY_MESSAGE : ARCHIVE_FAILED_MESSAGE);
  };

  return (
    <section aria-label="Archive">
      <Button
        variant="outline"
        type="button"
        ref={trigger}
        aria-disabled={busy || undefined}
        onClick={() => {
          if (busy) {
            return;
          }
          setError("");
          setOpen(true);
        }}
      >
        {label}
      </Button>
      {open && (
        <Dialog open onOpenChange={(next) => !next && !pending && setOpen(false)}>
          <DialogContent showCloseButton={false} finalFocus={() => trigger.current ?? true}>
            <DialogHeader>
              <DialogTitle>{verb === "archive" ? "Archive this task?" : "Restore this task?"}</DialogTitle>
              <DialogDescription>{description(task, verb)}</DialogDescription>
            </DialogHeader>
            {pending && <p role="status">Saving.</p>}
            {error !== "" && <p role="alert">{error}</p>}
            <DialogFooter>
              <Button type="button" variant="outline" disabled={pending} onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button type="button" disabled={pending} onClick={() => void confirm()}>
                {error === ARCHIVE_RETRY_MESSAGE ? "Try again" : label}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </section>
  );
}
