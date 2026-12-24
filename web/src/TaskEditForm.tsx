// Packet 019: the detail edit of the task page (KX-07, D-05). Explicit Save and Cancel. Pending,
// saved, denied and conflict states. The form never discards the user's unsaved text: after a
// conflict it keeps every value and saves against the revision that the server returned.
//
// Packet 030 (RT-03, DEC-45.9): a live reload changes the task of the page, never the base or the
// draft. When the reloaded `change_revision` differs from the base, the form shows "Changed by
// <name>" in a polite live region and the current values of the changed fields. Focus does not
// move. The save still sends the base `detail_revision` (D-05, CON-01).
//
// Packet 105 (spec 063 items 1, 4 and 5): the focused Save and Title keep the focus during the
// save. Each new change of another user adds a new text node to the status region, so a screen
// reader announces it also when the text is the same. After a 409 the form keeps the list of the
// current values that differ from the draft's old base.
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import type { ApiResult } from "./api";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import {
  type TaskDetail,
  type TaskUpdateBody,
  isTaskDetail,
  personName,
  updateTask,
} from "./taskApi";
import { type Team, listUsableTeams } from "./teamsApi";
import type { Guarded } from "./useTaskPage";

const FIELDS = ["title", "description", "team_id"];

export const CONFLICT_MESSAGE =
  "This task changed while you edited it. The current values are shown. Your changes are kept. " +
  "Save again to replace the current values.";

interface Draft {
  title: string;
  description: string;
  teamId: string;
}

function draftOf(task: TaskDetail): Draft {
  return { title: task.title, description: task.description ?? "", teamId: task.team.id };
}

// Only the fields that differ from the values that the form started from. An empty description
// clears the stored one.
function changes(base: TaskDetail, draft: Draft): TaskUpdateBody {
  const body: TaskUpdateBody = {};
  if (draft.title !== base.title) {
    body.title = draft.title;
  }
  if (draft.description !== (base.description ?? "")) {
    body.description = draft.description === "" ? null : draft.description;
  }
  if (draft.teamId !== base.team.id) {
    body.team_id = draft.teamId;
  }
  return body;
}

// Packet 030 (RT-03): the current values of the form fields that changed since the base.
function currentValues(base: TaskDetail, task: TaskDetail): [string, string][] {
  const values: [string, string][] = [];
  if (task.title !== base.title) {
    values.push(["Current title", task.title]);
  }
  if ((task.description ?? "") !== (base.description ?? "")) {
    values.push(["Current description", task.description ?? "No description."]);
  }
  if (task.team.id !== base.team.id) {
    values.push(["Current responsible team", task.team.name]);
  }
  return values;
}

function failureOf(result: ApiResult<TaskDetail>): string {
  switch (result.kind) {
    case "forbidden":
      return "You cannot edit this task.";
    case "not-found":
      return "This task is no longer available.";
    case "invalid-reference":
      return "The team is not available.";
    case "conflict":
      return CONFLICT_MESSAGE;
    default:
      return "The save failed. Try again.";
  }
}

interface TaskEditFormProps {
  task: TaskDetail;
  // True while another write of the page runs (one write at a time).
  busy: boolean;
  csrfToken: () => string;
  // Review round 1: every request of the form goes through the page guard (`request`, `write`).
  request: Guarded;
  write: Guarded;
  onDone: (notice: string) => void;
  onCancel: () => void;
}

export function TaskEditForm(props: TaskEditFormProps) {
  const { task, busy, csrfToken, request, write, onDone, onCancel } = props;
  // The values and the revision that the form edits. A conflict replaces them with the current
  // task, and the draft stays.
  const [base, setBase] = useState(task);
  const [draft, setDraft] = useState(() => draftOf(task));
  const [errors, setErrors] = useState<FieldErrors>({});
  const [alert, setAlert] = useState("");
  const [pending, setPending] = useState(false);
  const [teams, setTeams] = useState<Team[]>([]);
  // Packet 105 (spec 063 item 5): the current values of the last 409, against the old base.
  const [conflictValues, setConflictValues] = useState<[string, string][]>([]);
  // False after the form unmounts, so a write answer that arrives later changes no state.
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect(() => {
    // The page guard sends nothing after the page closed, and it hands a late 401 to the app
    // shell. A null answer (closed page) changes nothing.
    void request(() => listUsableTeams("user")).then((result) => {
      if (result?.kind === "ok") {
        setTeams(result.data);
      }
    });
  }, [request]);
  // The current team stays selectable, also when it is retired (only a new team must be usable).
  const options = teams.some((team) => team.id === base.team.id) ? teams : [base.team, ...teams];

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending || busy) {
      return;
    }
    const body = changes(base, draft);
    if (Object.keys(body).length === 0) {
      onCancel();
      return;
    }
    setPending(true);
    setErrors({});
    setAlert("");
    setConflictValues([]);
    const result = await write(() => updateTask(task.id, base.detail_revision, body, csrfToken()));
    if (!mounted.current) {
      return; // the form or the page closed: no state update
    }
    setPending(false);
    if (result === null) {
      return; // another write runs
    }
    if (result.kind === "ok") {
      onDone("Saved.");
      return;
    }
    if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, FIELDS));
      return;
    }
    if (result.kind === "conflict" && isTaskDetail(result.current, task.id)) {
      setConflictValues(currentValues(base, result.current));
      setBase(result.current);
    }
    if (result.kind !== "signed-out") {
      setAlert(failureOf(result));
    }
  };

  const formErrors = errors[FORM_LEVEL];
  // Packet 030 (RT-03): another change committed after the base. The name is the actor of the
  // latest committed change.
  const changed = task.change_revision !== base.change_revision;
  const current = changed ? currentValues(base, task) : conflictValues;
  return (
    <form className="panel" aria-label="Edit task" onSubmit={(event) => void submit(event)}>
      {pending && <p role="status">Saving.</p>}
      {alert !== "" && <p role="alert">{alert}</p>}
      <p role="status">
        {/* Packet 105: a new node for each change, keyed by its revision (spec 063 item 4) */}
        {changed && <span key={task.change_revision}>{`Changed by ${personName(task.updated_by)}.`}</span>}
      </p>
      {current.length > 0 && (
        <dl className="task-facts" aria-label="Current values">
          {current.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <FieldError id="edit-form-error" messages={formErrors} />
      <div className="field">
        <label htmlFor="edit-title">Title</label>
        <Input
          id="edit-title"
          value={draft.title}
          // Packet 105 (spec 063 item 1): Enter in the field saves, so the field keeps the focus
          readOnly={pending}
          aria-disabled={pending || undefined}
          onChange={(event) => setDraft({ ...draft, title: event.target.value })}
          {...describedBy("edit-title-error", errors.title)}
        />
        <FieldError id="edit-title-error" messages={errors.title} />
      </div>
      <div className="field">
        <label htmlFor="edit-description">Description</label>
        <Textarea
          id="edit-description"
          value={draft.description}
          disabled={pending}
          onChange={(event) => setDraft({ ...draft, description: event.target.value })}
          {...describedBy("edit-description-error", errors.description)}
        />
        <FieldError id="edit-description-error" messages={errors.description} />
      </div>
      <div className="field">
        <label htmlFor="edit-team">Responsible team</label>
        <NativeSelect
          id="edit-team"
          value={draft.teamId}
          disabled={pending}
          onChange={(event) => setDraft({ ...draft, teamId: event.target.value })}
          {...describedBy("edit-team-error", errors.team_id)}
        >
          {options.map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </NativeSelect>
        <FieldError id="edit-team-error" messages={errors.team_id} />
      </div>
      <div className="actions">
        {/* Packet 105 (spec 063 item 1): inactive, not disabled, during a write. submit() waits. */}
        <Button type="submit" aria-disabled={pending || busy || undefined}>
          Save
        </Button>
        <Button variant="outline" type="button" disabled={pending} onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
