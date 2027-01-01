// Packet 166 (I4-12b, spec 147 section e): the archive and restore control of the project page.
//
// AC-13, AT-27: the owner with the Contributor role and administrators archive and restore a
// project, in every lifecycle state (LIF-03). Only the manager view holds `revision`, so the page
// shows this control to them only. A Portfolio viewer and a Contributor who does not own the
// project get no control (AT-38), and the server answers 403 to a direct request.
//
// Each action asks for a confirmation in a Dialog. CON-01: the request sends the revision that the
// user saw. A conflict or an unchanged answer closes the Dialog and the page reads the project
// again, so the user checks the new state first. A retryable 503 keeps the Dialog open with a retry
// message. Nothing changes on a refusal.
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { type ProjectDetail, changeProjectArchive, isProjectDetail } from "./projectsApi";

export const PROJECT_ARCHIVE_CONFLICT_MESSAGE =
  "This project changed while you were deciding. The current project is shown. Check it and try again.";
export const PROJECT_ARCHIVE_RETRY_MESSAGE = "The server is busy. Nothing changed. Try again.";
export const PROJECT_ARCHIVE_FAILED_MESSAGE = "The change failed. Nothing changed. Try again later.";

const UNCHANGED = {
  archive: "The project is already archived. The current project is shown.",
  restore: "The project is not archived. The current project is shown.",
};
export const PROJECT_ARCHIVE_SAVED = { archive: "Project archived.", restore: "Project restored." };
const DENIED = {
  archive: "You cannot archive this project.",
  restore: "You cannot restore this project.",
};
const GONE = "This project is no longer available.";

type Verb = keyof typeof PROJECT_ARCHIVE_SAVED;

interface ProjectArchiveProps {
  project: ProjectDetail;
  csrfToken: string;
  // The answer of the write is the manager view. `notice` is the saved message.
  onSaved: (saved: ProjectDetail | null, session: SessionHandle | null, notice: string) => void;
  // A refusal that can mean the project changed: the page reads it again.
  onStale: () => void;
  onSignedOut: OnSignedOut;
}

// The message of an answer that closes the Dialog, or null to keep it open.
function closingMessage(result: ApiResult<ProjectDetail>, verb: Verb): string | null {
  switch (result.kind) {
    case "conflict":
      return PROJECT_ARCHIVE_CONFLICT_MESSAGE;
    case "archive-unchanged":
      return UNCHANGED[verb];
    case "forbidden":
      return DENIED[verb];
    case "not-found":
      return GONE;
    default:
      return null;
  }
}

function description(project: ProjectDetail, verb: Verb): string {
  const name = `${project.name} (${project.display_id})`;
  if (verb === "archive") {
    return `${name} leaves the active lists and boards. Its tasks keep their states and their own archive flags. You can restore it.`;
  }
  return `${name} returns to the active lists. Its tasks that are not archived on their own return to the bottom of their board columns.`;
}

export function ProjectArchive({ project, csrfToken, onSaved, onStale, onSignedOut }: ProjectArchiveProps) {
  const verb: Verb = project.archived ? "restore" : "archive";
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [alert, setAlert] = useState("");
  const trigger = useRef<HTMLButtonElement>(null);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const label = verb === "archive" ? "Archive project" : "Restore project";

  const confirm = async () => {
    if (pending || project.revision === undefined) {
      return;
    }
    setPending(true);
    setError("");
    setAlert("");
    const session = currentSession();
    const result = await changeProjectArchive(project.id, project.revision, verb === "archive", csrfToken);
    if (!mounted.current) {
      return;
    }
    setPending(false);
    if (result.kind === "signed-out") {
      setOpen(false);
      onSignedOut(result.reason);
      return;
    }
    if (result.kind === "ok") {
      setOpen(false);
      onSaved(isProjectDetail(result.data, project.id) ? result.data : null, session, PROJECT_ARCHIVE_SAVED[verb]);
      return;
    }
    const closing = closingMessage(result, verb);
    if (closing !== null) {
      setOpen(false);
      setAlert(closing);
      onStale();
      return;
    }
    const retry = result.kind === "failed" && result.retry === true;
    setError(retry ? PROJECT_ARCHIVE_RETRY_MESSAGE : PROJECT_ARCHIVE_FAILED_MESSAGE);
  };

  return (
    <section className="panel" aria-labelledby="project-archive-heading">
      <h3 id="project-archive-heading">Archive</h3>
      {alert !== "" && <p role="alert">{alert}</p>}
      <div className="actions">
        <Button
          variant="outline"
          type="button"
          ref={trigger}
          onClick={() => {
            setError("");
            setAlert("");
            setOpen(true);
          }}
        >
          {label}
        </Button>
      </div>
      {open && (
        <Dialog open onOpenChange={(next) => !next && !pending && setOpen(false)}>
          <DialogContent showCloseButton={false} finalFocus={() => trigger.current ?? true}>
            <DialogHeader>
              <DialogTitle>{verb === "archive" ? "Archive this project?" : "Restore this project?"}</DialogTitle>
              <DialogDescription>{description(project, verb)}</DialogDescription>
            </DialogHeader>
            {pending && <p role="status">Saving.</p>}
            {error !== "" && <p role="alert">{error}</p>}
            <DialogFooter>
              <Button type="button" variant="outline" disabled={pending} onClick={() => setOpen(false)}>
                Cancel
              </Button>
              {/* Inactive, not disabled, during the save, so the focused button keeps the focus. */}
              <Button type="button" aria-disabled={pending || undefined} onClick={() => void confirm()}>
                {error === PROJECT_ARCHIVE_RETRY_MESSAGE ? "Try again" : label}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </section>
  );
}
