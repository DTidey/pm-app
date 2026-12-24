// Packet 100 (I3-15, CF-06, KX-07, spec 065 section f): the custom field section of the task page.
// It lists every active field of the task that the server returns (packet 086), in its order:
// organisation fields, then the project custom fields. Each field shows its label, its help text
// and its value. A stored inactive person shows as inactive (CF-08). With no field, the section
// is absent.
//
// A writer edits one field at a time. The save is a detail edit: `PATCH` with `custom_values` and
// `If-Match` on the detail revision that the editor opened with (D-05, CON-01). Each refusal of
// packet 086 shows next to its editor, and the editor keeps the draft.
//
// AC-29 rules 3 to 5: a purge of the field values (a project move, a `view.refetch`, a purge of
// another tab, fieldPurge.ts) closes an open editor and discards its draft at once. So does a
// reload that no longer holds the field, for example after a retirement. A write or a search
// that started before a purge changes nothing (purge generation).
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import type { ApiResult } from "./api";
import { type Draft, EMPTY_TEXT, displayValue, draftOf, valueOf, valueRule } from "./customFields";
import { FieldEditor } from "./FieldEditor";
import { useFieldPurges } from "./fieldPurge";
import { type FieldValue, type TaskDetail, isTaskDetail, updateTask } from "./taskApi";
import type { Guarded } from "./useTaskPage";

export const FIELD_EDITOR_CLOSED =
  "The field values were refreshed. The field editor closed and its unsaved value was discarded.";
export const FIELD_GONE = "This field is no longer available. The editor closed and its unsaved value was discarded.";
export const FIELD_CONFLICT =
  "This task changed while you edited the field. The current value is shown. Your value is kept. " +
  "Save again to replace the current value.";

interface TaskFieldsProps {
  task: TaskDetail;
  writer: boolean;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  // The page notice (TaskDetail). The section has no live region of its own.
  report: (notice: string, alert: string) => void;
}

function fieldId(field: FieldValue): string {
  return `field-${field.key}`;
}

export function TaskFields({ task, writer, busy, csrfToken, request, write, report }: TaskFieldsProps) {
  const fields = task.custom_fields ?? [];
  const [editing, setEditing] = useState<string | null>(null);
  const reportRef = useRef(report);
  useEffect(() => {
    reportRef.current = report;
  });
  const setNotice = (notice: string) => reportRef.current(notice, "");
  const editingRef = useRef(editing);
  useEffect(() => {
    editingRef.current = editing;
  }, [editing]);
  const purges = useFieldPurges();
  useEffect(
    () =>
      purges.subscribe((purged) => {
        if (purged === task.id && editingRef.current !== null) {
          editingRef.current = null;
          setEditing(null);
          reportRef.current(FIELD_EDITOR_CLOSED, "");
        }
      }),
    [purges, task.id],
  );
  // A reload without the edited field (retired, or a removed project field) closes the editor.
  const gone = editing !== null && !fields.some((field) => field.key === editing);
  useEffect(() => {
    if (gone) {
      setEditing(null);
      reportRef.current(FIELD_GONE, "");
    }
  }, [gone]);
  if (fields.length === 0) {
    return null;
  }
  return (
    <section aria-labelledby="fields-heading" className="task-fields">
      <h3 id="fields-heading">Fields</h3>
      <dl>
        {fields.map((field) => (
          <div key={field.key} className="task-field">
            <dt id={`${fieldId(field)}-label`}>{field.label}</dt>
            <dd>
              {field.help_text && <p className="field-help">{field.help_text}</p>}
              <p className="field-value">{displayValue(field, field.value, field.people) ?? EMPTY_TEXT}</p>
              {writer && editing !== field.key && (
                <Button
                  variant="outline"
                  size="xs"
                  type="button"
                  disabled={busy}
                  aria-label={`Set ${field.label}`}
                  onClick={() => {
                    setNotice("");
                    setEditing(field.key);
                  }}
                >
                  Set
                </Button>
              )}
              {writer && editing === field.key && (
                <ValueForm
                  key={field.key}
                  task={task}
                  field={field}
                  busy={busy}
                  csrfToken={csrfToken}
                  request={request}
                  write={write}
                  onClose={(message) => {
                    setEditing(null);
                    setNotice(message);
                  }}
                />
              )}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

// The refusal of a value write, next to the editor. A 401 ends the session elsewhere.
function refusalOf(result: ApiResult<TaskDetail>, field: FieldValue): string {
  switch (result.kind) {
    case "field-refused":
      if (result.problem === "field_value_not_valid") {
        return `The value is not valid for ${field.label}. ${valueRule(field)} Nothing was saved.`;
      }
      return "This field is not available on this task. Nothing was saved.";
    case "conflict":
      return FIELD_CONFLICT;
    case "forbidden":
      return "You cannot edit the fields of this task now. Nothing was saved.";
    case "invalid":
      return result.items.map((item) => item.msg).join(" ") || "The value is not valid. Nothing was saved.";
    case "signed-out":
      return "";
    default:
      return "The save failed. Try again.";
  }
}

interface ValueFormProps {
  task: TaskDetail;
  field: FieldValue;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  onClose: (notice: string) => void;
}

function ValueForm({ task, field, busy, csrfToken, request, write, onClose }: ValueFormProps) {
  // The detail revision that the editor opened with. A conflict replaces it, and the draft stays.
  const [revision, setRevision] = useState(task.detail_revision);
  const [draft, setDraft] = useState<Draft>(() => draftOf(field, field.value, field.people));
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const purges = useFieldPurges();
  const opened = useRef(purges.generation(task.id));
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const id = fieldId(field);
  const errorId = error === "" ? undefined : `${id}-error`;

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending) {
      return;
    }
    setPending(true);
    setError("");
    const body = { custom_values: { [field.key]: valueOf(field, draft) } };
    const result = await write(() => updateTask(task.id, revision, body, csrfToken()));
    if (!mounted.current) {
      return; // the editor or the page closed: no state update
    }
    // Round 3: a null answer (another write runs, or a purge dropped it) ends the pending state
    // too. A purge closes the form itself (TaskFields).
    setPending(false);
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      onClose("Saved.");
      return;
    }
    if (result.kind === "conflict" && isTaskDetail(result.current, task.id)) {
      setRevision(result.current.detail_revision);
    }
    setError(refusalOf(result, field));
  };

  return (
    <form className="panel field-form" aria-label={`Set ${field.label}`} onSubmit={(event) => void submit(event)}>
      {pending && <p role="status">Saving.</p>}
      <FieldEditor
        field={field}
        idBase={id}
        draft={draft}
        onChange={setDraft}
        disabled={pending}
        errorId={errorId}
        record={{ taskId: task.id }}
        send={(call) => request(call, false)}
        stale={() => purges.generation(task.id) !== opened.current}
      />
      {errorId !== undefined && (
        <p id={errorId} role="alert" className="field-error">
          {error}
        </p>
      )}
      <div className="actions">
        <Button type="submit" size="sm" disabled={pending || busy}>
          Save
        </Button>
        <Button variant="outline" size="sm" type="button" disabled={pending} onClick={() => onClose("")}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
