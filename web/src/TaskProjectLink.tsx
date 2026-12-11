// Packet 043: the project-link control of the task page (AC-15, KX-07).
//
// KX-07: only an actor who can perform the operation sees the control. The server lists the
// choices that the write allows (the options route), and it checks every request again.
// 03-access-control section 2.1 and 01-work-management "Change task project link": before the
// user confirms, the form shows the destination audience and what becomes visible to it.
import { type FormEvent, useEffect, useRef, useState } from "react";

import type { ApiResult } from "./api";
import {
  type LinkDestination,
  type ProjectLinkOptions,
  type TaskDetail,
  getProjectLinkOptions,
  linkProject,
  personName,
} from "./taskApi";
import type { Guarded } from "./useTaskPage";

const OPERATIONAL = "operational";

export const LINK_CONFLICT_MESSAGE =
  "This task changed while you chose the project. The current values are shown. " +
  "Check the destination and confirm again.";

const FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  "not-found": "You cannot move this task to that project, or the task or the project is no longer available.",
  conflict: LINK_CONFLICT_MESSAGE,
  invalid: "The project could not be changed.",
};

function names(items: { name: string }[]): string {
  return items.map((item) => (item.name === "" ? "Unnamed user" : item.name)).join(", ");
}

// The people who read the task after the move. Portfolio viewers read no task (AC-02).
function Audience({ destination, team }: { destination: LinkDestination | null; team: string }) {
  if (destination === null) {
    return (
      <ul>
        <li>Contributor members of {team}</li>
        <li>Service administrators</li>
      </ul>
    );
  }
  if (destination.visibility === "organisation") {
    return (
      <ul>
        <li>All Contributors and service administrators (organisation visibility)</li>
      </ul>
    );
  }
  return (
    <ul>
      <li>The owner: {personName(destination.owner)}</li>
      {destination.people.length > 0 && <li>People with access: {names(destination.people)}</li>}
      {destination.teams.length > 0 && <li>Contributor members of the teams: {names(destination.teams)}</li>}
      <li>Service administrators</li>
    </ul>
  );
}

interface PreviewProps {
  task: TaskDetail;
  options: ProjectLinkOptions;
  chosen: string;
}

function Preview({ task, options, chosen }: PreviewProps) {
  const destination = options.destinations.find((item) => item.project.id === chosen) ?? null;
  return (
    <section aria-labelledby="link-preview-heading">
      <h4 id="link-preview-heading">Who can read the task after the move</h4>
      <Audience destination={destination} team={options.team.name} />
      <p>The task description, comments and activity become visible to this audience.</p>
      {task.project !== null && (
        <p>The move removes the task&apos;s values in the custom fields of {task.project.name}.</p>
      )}
      <p>Description that becomes visible:</p>
      <p className="task-description">{task.description ?? "No description."}</p>
    </section>
  );
}

interface TaskProjectLinkProps {
  task: TaskDetail;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  report: (notice: string, alert: string) => void;
}

export function TaskProjectLink(props: TaskProjectLinkProps) {
  const { task, busy, csrfToken, request, write, report } = props;
  const [options, setOptions] = useState<ProjectLinkOptions | null>(null);
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState("");
  const [alert, setAlert] = useState("");
  const [pending, setPending] = useState(false);
  // A refused move can mean that the choices changed, so it reloads them.
  const [version, setVersion] = useState(0);
  const loads = useRef(0);
  // The choices depend on the scope and the archive state, so they reload when one changes. A
  // stale list goes at once, and an older answer changes nothing.
  const scope = `${task.team.id}:${task.project?.id ?? ""}:${String(task.archived)}`;

  useEffect(() => {
    const load = ++loads.current;
    setOptions(null);
    void request(() => getProjectLinkOptions(task.id, "background")).then((result) => {
      if (result === null || load !== loads.current) {
        return; // the page closed, or a newer list is loading
      }
      // A denied or failed list shows no control. The server still checks every request.
      setOptions(result.kind === "ok" ? result.data : null);
    });
  }, [request, task.id, scope, version]);

  const choices = options === null ? [] : options.destinations;
  const canDetach = options?.detach === true;
  if (options === null || (!canDetach && choices.length === 0)) {
    return null;
  }
  const valid = (chosen === OPERATIONAL && canDetach) || choices.some((item) => item.project.id === chosen);

  const close = () => {
    setOpen(false);
    setChosen("");
    setAlert("");
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending || !valid) {
      return;
    }
    setPending(true);
    setAlert("");
    const target = chosen === OPERATIONAL ? null : chosen;
    const result = await write(() => linkProject(task.id, task.detail_revision, target, csrfToken()));
    setPending(false);
    if (result === null || result.kind === "signed-out") {
      return;
    }
    if (result.kind === "ok") {
      close();
      report("Project changed.", "");
      return;
    }
    setAlert(FAILURES[result.kind] ?? "The move failed. Try again.");
    setVersion((value) => value + 1);
  };

  if (!open) {
    return (
      <button
        type="button"
        disabled={busy}
        onClick={() => {
          report("", "");
          setOpen(true);
        }}
      >
        Change project
      </button>
    );
  }
  return (
    <form className="panel" aria-label="Change project" onSubmit={(event) => void submit(event)}>
      {pending && <p role="status">Moving the task.</p>}
      {alert !== "" && <p role="alert">{alert}</p>}
      <div className="field">
        <label htmlFor="link-destination">Move to</label>
        <select
          id="link-destination"
          value={chosen}
          disabled={pending}
          onChange={(event) => {
            setChosen(event.target.value);
            setAlert("");
          }}
        >
          <option value="">Choose a destination</option>
          {canDetach && <option value={OPERATIONAL}>Operational (no project)</option>}
          {choices.map((item) => (
            <option key={item.project.id} value={item.project.id}>
              {item.project.name} ({item.project.display_id})
            </option>
          ))}
        </select>
      </div>
      {options.total > choices.length && (
        <p>The list shows the first {choices.length} of {options.total} projects.</p>
      )}
      {valid && <Preview task={task} options={options} chosen={chosen} />}
      <div className="actions">
        <button type="submit" disabled={pending || busy || !valid}>
          Move task
        </button>
        <button type="button" disabled={pending} onClick={close}>
          Cancel
        </button>
      </div>
    </form>
  );
}
