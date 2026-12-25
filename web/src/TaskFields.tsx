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
//
// Packet 117 (spec 065 section g): while a CF-10 change of a field is active, the field shows the
// state words of the field list next to its value, and its Set and Save controls are disabled
// with a reason. The page reads again on a timer until the change ends (TaskDetail).
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import type { ApiResult } from "./api";
import { type Draft, EMPTY_TEXT, displayValue, draftOf, valueOf, valueRule } from "./customFields";
import { FieldEditor } from "./FieldEditor";
import { activeChangeText } from "./fieldLabels";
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

export const FIELD_HELD = "You can set this field when the change ends.";

function fieldId(field: FieldValue): string {
  return `field-${field.key}`;
}

// Packet 117: true while a field of the task has an active CF-10 change.
export function fieldsChanging(task: TaskDetail): boolean {
  return (task.custom_fields ?? []).some((field) => activeChangeText(field.change_state) !== null);
}

// The state words of an active change and, for a writer, why the controls are disabled. A
// polite status region, as on the field list: a screen reader hears the change, and the focus
// stays where it is.
function ChangeNote({ field, writer }: { field: FieldValue; writer: boolean }) {
  const text = activeChangeText(field.change_state);
  if (text === null) {
    return null;
  }
  return (
    <>
      <p className="field-change" role="status" id={`${fieldId(field)}-change`}>
        {text}
      </p>
      {writer && (
        <p className="field-help" id={`${fieldId(field)}-held`}>
          {FIELD_HELD}
        </p>
      )}
    </>
  );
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
          <FieldItem
            key={field.key}
            field={field}
            editing={editing === field.key}
            onEdit={() => {
              setNotice("");
              setEditing(field.key);
            }}
            onClose={(message) => {
              setEditing(null);
              setNotice(message);
            }}
            task={task}
            writer={writer}
            busy={busy}
            csrfToken={csrfToken}
            request={request}
            write={write}
          />
        ))}
      </dl>
    </section>
  );
}

interface FieldItemProps extends Omit<TaskFieldsProps, "report"> {
  field: FieldValue;
  editing: boolean;
  onEdit: () => void;
  onClose: (notice: string) => void;
}

// One field: its label, help text, value, the state of an active change and its editor.
function FieldItem({ field, editing, onEdit, onClose, writer, busy, ...rest }: FieldItemProps) {
  const held = activeChangeText(field.change_state) !== null;
  const reason = held ? `${fieldId(field)}-change ${fieldId(field)}-held` : undefined;
  return (
    <div className="task-field">
      <dt id={`${fieldId(field)}-label`}>{field.label}</dt>
      <dd>
        {field.help_text && <p className="field-help">{field.help_text}</p>}
        <p className="field-value">{displayValue(field, field.value, field.people) ?? EMPTY_TEXT}</p>
        <ChangeNote field={field} writer={writer} />
        {writer && !editing && (
          <Button
            variant="outline"
            size="xs"
            type="button"
            disabled={busy}
            // Inactive, not disabled, while a change runs: a timed read then keeps the focus on it
            // (packet 105), and Tab still reaches it with its reason
            aria-disabled={held || undefined}
            aria-describedby={reason}
            aria-label={`Set ${field.label}`}
            onClick={held ? undefined : onEdit}
          >
            Set
          </Button>
        )}
        {writer && editing && <ValueForm {...rest} field={field} busy={busy} held={reason} onClose={onClose} />}
      </dd>
    </div>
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
  // Packet 117: the IDs of the change note while a change of the field is active, else undefined.
  // An editor that opened before the change keeps its draft, and Save waits for the end.
  held: string | undefined;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  onClose: (notice: string) => void;
}

function ValueForm({ task, field, busy, held, csrfToken, request, write, onClose }: ValueFormProps) {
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
    if (pending || held !== undefined) {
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
        <Button
          type="submit"
          size="sm"
          disabled={pending || busy}
          aria-disabled={held !== undefined || undefined}
          aria-describedby={held}
        >
          Save
        </Button>
        <Button variant="outline" size="sm" type="button" disabled={pending} onClick={() => onClose("")}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
