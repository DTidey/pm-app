// Packet 043: the project-link control of the task page (AC-15, KX-07).
//
// KX-07: only an actor who can perform the operation sees the control. The server lists the
// choices that the write allows (the options route), and it checks every request again.
// 03-access-control section 2.1 and 01-work-management "Change task project link": before the
// user confirms, the form shows the destination audience and what becomes visible to it.
//
// Packet 077 (spec 065 section b, AT-105): the preview shows the description and the comments of
// the options snapshot, never a hidden body. The move sends the token of the chosen preview. A
// `comments` change purges the cached preview at once, in every tab (`discussionPurge.ts`), and
// an answer to an options request from before the purge changes nothing.
import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import { type ApiResult, currentSession, isCurrentSession } from "./api";
import { Preview } from "./LinkPreview";
import { type ProjectLinkOptions, type TaskDetail, linkProject } from "./taskApi";
import { type PreviewLoad, usePreviewLoad } from "./usePreviewLoad";
import type { Guarded } from "./useTaskPage";

const OPERATIONAL = "operational";

export const LINK_CONFLICT_MESSAGE =
  "This task changed while you chose the project. The current values are shown. " +
  "Check the destination and confirm again.";

// Packet 077: the confirmed preview changed (a comment, the description or the audience).
export const PREVIEW_CHANGED_MESSAGE =
  "What the move makes visible changed. Check the new preview and confirm again.";

const FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  "not-found": "You cannot move this task to that project, or the task or the project is no longer available.",
  conflict: LINK_CONFLICT_MESSAGE,
  invalid: "The project could not be changed.",
};

// The token of the chosen preview: a project, or operational work (null without detach).
function tokenOf(options: ProjectLinkOptions, chosen: string): string | null {
  if (chosen === OPERATIONAL) {
    return options.detach_preview_token;
  }
  return options.destinations.find((item) => item.project.id === chosen)?.preview_token ?? null;
}

interface TaskProjectLinkProps {
  task: TaskDetail;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  // Round 5: the not-found purge of the page, run only for a current answer
  lose: () => void;
  report: (notice: string, alert: string) => void;
}

// What the move needs: the confirmed preview and the page callbacks.
interface MoveInput {
  task: TaskDetail;
  options: ProjectLinkOptions;
  chosen: string;
  token: string;
  props: TaskProjectLinkProps;
  preview: PreviewLoad;
  done: () => void;
}

// The move of a confirmed preview. Returns when the answer is handled.
async function move({ task, options, chosen, token, props, preview, done }: MoveInput): Promise<void> {
  const { csrfToken, write, report } = props;
  report("", "");
  const target = chosen === OPERATIONAL ? null : chosen;
  // Packet 051 round 3: the options reload after a failure runs only in the session of the write.
  const session = currentSession();
  // Packet 030 round 2: a 404 here is also the denial of the move (DEC-37.8), so it does not
  // purge. The reload after the answer decides whether the task is still readable.
  const result = await write(
    // Round 2: the revision of the options snapshot, which the token binds.
    () => linkProject(task.id, options.detail_revision, target, token, csrfToken()),
    false,
  );
  if (result === null || result.kind === "signed-out") {
    return;
  }
  if (result.kind === "ok") {
    done();
    report("Project changed.", "");
    return;
  }
  // Round 2: the page shows the answer, so it stays when the refreshed choices hide the form.
  const changed = result.kind === "conflict" && result.problem === "link_preview_changed";
  report("", changed ? PREVIEW_CHANGED_MESSAGE : (FAILURES[result.kind] ?? "The move failed. Try again."));
  // Round 4 (PM-84 A): the reload after the failure can fail too, and then the task and its
  // list stay the same objects. So the list goes now, an answer still in flight is dropped,
  // and nothing shows until a new options load for the current task succeeds.
  preview.discard();
  if (isCurrentSession(session)) {
    preview.reload();
  }
}

interface LinkFormProps {
  task: TaskDetail;
  options: ProjectLinkOptions;
  chosen: string;
  choose: (value: string) => void;
  pending: boolean;
  busy: boolean;
  current: boolean;
  complete: boolean;
  valid: boolean;
  submit: (event: FormEvent<HTMLFormElement>) => void;
  close: () => void;
}

function LinkForm(props: LinkFormProps) {
  const { task, options, chosen, choose, pending, busy, current, complete, valid, submit, close } = props;
  const choices = options.destinations;
  return (
    <form className="panel" aria-label="Change project" onSubmit={submit}>
      {pending && <p role="status">Moving the task.</p>}
      <div className="field">
        <label htmlFor="link-destination">Move to</label>
        <NativeSelect id="link-destination" value={chosen} disabled={pending} onChange={(event) => choose(event.target.value)}>
          <option value="">Choose a destination</option>
          {options.detach && <option value={OPERATIONAL}>Operational (no project)</option>}
          {choices.map((item) => (
            <option key={item.project.id} value={item.project.id}>
              {item.project.name} ({item.project.display_id})
            </option>
          ))}
        </NativeSelect>
      </div>
      {options.total > choices.length && (
        <p>The list shows the first {choices.length} of {options.total} projects.</p>
      )}
      {!current && <p role="status">The choices are being refreshed.</p>}
      {valid && current && <Preview task={task} options={options} chosen={chosen} />}
      {/* Packet 086 (CF-17): every move removes the values of the current project's fields. */}
      {valid && current && (options.removed_fields ?? []).length > 0 && (
        <p>
          The move removes the values of these fields of the current project:{" "}
          {(options.removed_fields ?? []).map((field) => field.label).join(", ")}.
        </p>
      )}
      {valid && current && !complete && <p role="status">Loading the comments of the preview.</p>}
      <div className="actions">
        <Button type="submit" disabled={pending || busy || !valid || !current || !complete}>
          Move task
        </Button>
        <Button variant="outline" type="button" disabled={pending} onClick={close}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function TaskProjectLink(props: TaskProjectLinkProps) {
  const { task, busy, request, lose, report } = props;
  const preview = usePreviewLoad(task, request, lose);
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState("");
  const [pending, setPending] = useState(false);
  const options = preview.answer?.data ?? null;
  // Round 3 (AC-15, section 2.1): after a task reload, the shown list can belong to an older
  // load. Its audience is then not the audience of the move that the current revision would
  // make, so the preview and the confirmation wait.
  const current = preview.answer !== null && preview.answer.load === task;
  const complete = preview.answer?.complete === true;
  if (options === null || (!options.detach && options.destinations.length === 0)) {
    return null;
  }
  const valid =
    (chosen === OPERATIONAL && options.detach) || options.destinations.some((item) => item.project.id === chosen);
  const token = tokenOf(options, chosen);
  const close = () => {
    setOpen(false);
    setChosen("");
  };
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending || !valid || !current || !complete || token === null) {
      return;
    }
    setPending(true);
    await move({ task, options, chosen, token, props, preview, done: close }).finally(() => setPending(false));
  };
  if (!open) {
    const start = () => {
      report("", "");
      setOpen(true);
    };
    return (
      <Button variant="outline" type="button" disabled={busy} onClick={start}>
        Change project
      </Button>
    );
  }
  const form = { task, options, chosen, choose: setChosen, pending, busy, current, complete, valid, close };
  return <LinkForm {...form} submit={(event) => void submit(event)} />;
}
