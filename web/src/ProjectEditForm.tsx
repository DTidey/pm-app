// Packet 152 (AC-10, PR-02, PR-03, D-05): the edit form of the project page, for the owner and
// administrators. It sends the changed fields only, with `If-Match` on the revision of its base
// (packet 150). Explicit Save and Cancel, and a pending state (KX-07).
//
// The boxes have no `maxLength`, so a long paste is never cut (no silent truncation, section 12.1).
// A counter shows each limit (DEC-62.11). A value over a limit shows an error and sends nothing.
// After a 409 the form keeps the draft, takes the current project as its base and lists the current
// values that differ, as the task page does (packet 019). Save again replaces them.
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import { LIFECYCLE_LABELS, type LifecycleStatus, PRIORITY_LABELS, type Priority } from "./labels";
import {
  PROJECT_DESCRIPTION_MAX,
  PROJECT_NAME_MAX,
  type ProjectDetail,
  type ProjectUpdateBody,
  isProjectDetail,
  textLength,
  updateProject,
} from "./projectsApi";

const FIELDS = ["name", "description", "start_date", "target_date", "priority", "lifecycle_status"];

export const CONFLICT_MESSAGE =
  "This project changed while you edited it. The current values are shown. Your changes are kept. " +
  "Save again to replace the current values.";
export const DATES_MESSAGE = "The target date cannot be before the start date.";

const STALE_MESSAGES = {
  conflict: CONFLICT_MESSAGE,
  forbidden: "You cannot edit this project.",
  "not-found": "This project is no longer available.",
};

const number = new Intl.NumberFormat("en-GB");

interface Draft {
  name: string;
  description: string;
  start_date: string;
  target_date: string;
  priority: Priority;
  lifecycle_status: LifecycleStatus;
}

function draftOf(project: ProjectDetail): Draft {
  return {
    name: project.name,
    description: project.description ?? "",
    start_date: project.start_date ?? "",
    target_date: project.target_date ?? "",
    priority: project.priority,
    lifecycle_status: project.lifecycle_status,
  };
}

// Only the fields that differ from the base. An empty description or date clears the stored one.
function changes(base: ProjectDetail, draft: Draft): ProjectUpdateBody {
  const body: ProjectUpdateBody = {};
  const from = draftOf(base);
  if (draft.name !== from.name) body.name = draft.name;
  for (const key of ["description", "start_date", "target_date"] as const) {
    if (draft[key] !== from[key]) body[key] = draft[key] === "" ? null : draft[key];
  }
  if (draft.priority !== from.priority) body.priority = draft.priority;
  if (draft.lifecycle_status !== from.lifecycle_status) body.lifecycle_status = draft.lifecycle_status;
  return body;
}

// The current values of the fields that differ between the old base and the current project.
function currentValues(base: ProjectDetail, current: ProjectDetail): [string, string][] {
  const before = draftOf(base);
  const after = draftOf(current);
  const labels: [keyof Draft, string][] = [
    ["name", "Current name"],
    ["description", "Current description"],
    ["start_date", "Current start date"],
    ["target_date", "Current target date"],
    ["priority", "Current priority"],
    ["lifecycle_status", "Current status"],
  ];
  return labels
    .filter(([key]) => before[key] !== after[key])
    .map(([key, label]) => [label, shown(key, after)]);
}

function shown(key: keyof Draft, draft: Draft): string {
  if (key === "priority") return PRIORITY_LABELS[draft.priority];
  if (key === "lifecycle_status") return LIFECYCLE_LABELS[draft.lifecycle_status];
  return draft[key] === "" ? "Not set" : draft[key];
}

function overBy(text: string, max: number): number {
  return textLength(text) - max;
}

function tooLong(what: string, over: number): string {
  return `The ${what} is too long. Remove ${number.format(over)} ${over === 1 ? "character" : "characters"}.`;
}

// The errors of a draft that the server refuses for sure. Blank and long names, long descriptions.
function localErrors(draft: Draft): FieldErrors {
  const errors: FieldErrors = {};
  if (draft.name.trim() === "") {
    errors.name = ["Enter a name."];
  } else if (overBy(draft.name, PROJECT_NAME_MAX) > 0) {
    errors.name = [tooLong("name", overBy(draft.name, PROJECT_NAME_MAX))];
  }
  if (overBy(draft.description, PROJECT_DESCRIPTION_MAX) > 0) {
    errors.description = [tooLong("description", overBy(draft.description, PROJECT_DESCRIPTION_MAX))];
  }
  return errors;
}

interface ProjectEditFormProps {
  project: ProjectDetail;
  csrfToken: string;
  // The session of the write, so the page reloads only while it is current (packet 051 round 3).
  // `saved` is the answer of the save when it is a record of this project, else null.
  onSaved: (saved: ProjectDetail | null, session: SessionHandle | null) => void;
  // A refusal that can mean the project changed state: the page reads it again.
  onStale: () => void;
  onCancel: () => void;
  onSignedOut: OnSignedOut;
}

// Packet 172 (CF-05): the next ordinary edit of a project needs a value for each required field.
// The edit form holds no field value, so the refusal names the field to set first.
export function requiredFirst(project: ProjectDetail, key: string | undefined): string {
  const label = project.custom_values?.find((field) => field.key === key)?.label ?? "A required field";
  return `${label} needs a value first. Set it in the fields of this project, then save again.`;
}

export function ProjectEditForm(props: ProjectEditFormProps) {
  const { project, csrfToken, onSaved, onStale, onCancel, onSignedOut } = props;
  const [base, setBase] = useState(project);
  const [draft, setDraft] = useState(() => draftOf(project));
  const [errors, setErrors] = useState<FieldErrors>({});
  const [conflictValues, setConflictValues] = useState<[string, string][]>([]);
  const [pending, setPending] = useState(false);
  // Round 2: after a 409 whose `current` is not a project record, the page project at that time.
  // The next page project (the reread) becomes the base, so Save again uses its revision.
  const [awaitingBase, setAwaitingBase] = useState<ProjectDetail | null>(null);
  if (awaitingBase !== null && project !== awaitingBase) {
    setAwaitingBase(null);
    setConflictValues(currentValues(base, project));
    setBase(project);
  }
  const pendingRef = useRef(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const set = <K extends keyof Draft>(key: K, value: Draft[K]) =>
    setDraft((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    const local = localErrors(draft);
    if (Object.keys(local).length > 0) {
      setErrors(local);
      return;
    }
    const body = changes(base, draft);
    if (Object.keys(body).length === 0) {
      onCancel();
      return;
    }
    if (base.revision === undefined) {
      setErrors({ [FORM_LEVEL]: ["You cannot edit this project."] });
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    setConflictValues([]);
    const session = currentSession();
    const result = await updateProject(project.id, base.revision, body, csrfToken);
    pendingRef.current = false;
    if (!mounted.current) {
      return; // the page closed: no state update
    }
    setPending(false);
    apply(result, session);
  };

  // The answer of a save: the page reloads after a success, and after a refusal that can mean the
  // project changed (409, 403, 404).
  const apply = (result: ApiResult<ProjectDetail>, session: SessionHandle | null) => {
    if (result.kind === "ok") {
      onSaved(isProjectDetail(result.data, project.id) ? result.data : null, session);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, FIELDS));
    } else if (result.kind === "dates-not-valid") {
      setErrors({ target_date: [DATES_MESSAGE] });
    } else if (result.kind === "conflict" || result.kind === "forbidden" || result.kind === "not-found") {
      if (result.kind === "conflict" && isProjectDetail(result.current, project.id)) {
        setConflictValues(currentValues(base, result.current));
        setBase(result.current);
      } else if (result.kind === "conflict") {
        setAwaitingBase(project);
      }
      setErrors({ [FORM_LEVEL]: [STALE_MESSAGES[result.kind]] });
      onStale();
    } else if (result.kind === "field-refused" && result.problem === "field_value_not_valid") {
      setErrors({ [FORM_LEVEL]: [requiredFirst(project, result.key)] });
    } else {
      setErrors({ [FORM_LEVEL]: ["The save failed. Try again."] });
    }
  };

  return (
    <form className="panel" aria-labelledby="project-edit-heading" onSubmit={(event) => void submit(event)} noValidate>
      <h3 id="project-edit-heading">Edit project</h3>
      {pending && <p role="status">Saving.</p>}
      <FieldError id="project-edit-error" messages={errors[FORM_LEVEL]} />
      {conflictValues.length > 0 && (
        <dl className="task-facts" aria-label="Current values">
          {conflictValues.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <LimitedField
        id="project-edit-name"
        label="Name"
        value={draft.name}
        max={PROJECT_NAME_MAX}
        pending={pending}
        errors={errors.name}
        onChange={(value) => set("name", value)}
      />
      <LimitedField
        id="project-edit-description"
        label="Description (optional)"
        value={draft.description}
        max={PROJECT_DESCRIPTION_MAX}
        pending={pending}
        errors={errors.description}
        onChange={(value) => set("description", value)}
        multiline
      />
      <DateField id="project-edit-start" label="Start date (optional)" value={draft.start_date}
        pending={pending} errors={errors.start_date} onChange={(value) => set("start_date", value)} />
      <DateField id="project-edit-target" label="Target date (optional)" value={draft.target_date}
        pending={pending} errors={errors.target_date} onChange={(value) => set("target_date", value)} />
      <ChoiceField id="project-edit-priority" label="Priority" value={draft.priority} labels={PRIORITY_LABELS}
        pending={pending} errors={errors.priority} onChange={(value) => set("priority", value)} />
      <ChoiceField id="project-edit-status" label="Status" value={draft.lifecycle_status} labels={LIFECYCLE_LABELS}
        pending={pending} errors={errors.lifecycle_status} onChange={(value) => set("lifecycle_status", value)} />
      <div className="actions">
        {/* Inactive, not disabled, during the save, so the focused button keeps the focus. */}
        <Button type="submit" aria-disabled={pending || undefined}>
          Save
        </Button>
        <Button variant="outline" type="button" disabled={pending} onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

interface LimitedFieldProps {
  id: string;
  label: string;
  value: string;
  max: number;
  pending: boolean;
  errors: string[] | undefined;
  onChange: (value: string) => void;
  multiline?: boolean;
}

// A text box with a character counter and no `maxLength` (no silent truncation).
function LimitedField({ id, label, value, max, pending, errors, onChange, multiline }: LimitedFieldProps) {
  const count = textLength(value);
  const counterId = `${id}-count`;
  const errorId = `${id}-error`;
  const invalid = describedBy(errorId, errors);
  const control = {
    id,
    value,
    readOnly: pending,
    "aria-invalid": invalid["aria-invalid"] ?? (count > max || undefined),
    "aria-describedby": [counterId, invalid["aria-describedby"]].filter(Boolean).join(" "),
  };
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {multiline === true ? (
        <Textarea {...control} onChange={(event) => onChange(event.target.value)} />
      ) : (
        <Input {...control} onChange={(event) => onChange(event.target.value)} />
      )}
      <p id={counterId} className={count > max ? "field-error" : "text-sm text-muted-foreground"}>
        {number.format(count)} of {number.format(max)} characters
      </p>
      <FieldError id={errorId} messages={errors} />
    </div>
  );
}

interface DateFieldProps {
  id: string;
  label: string;
  value: string;
  pending: boolean;
  errors: string[] | undefined;
  onChange: (value: string) => void;
}

function DateField({ id, label, value, pending, errors, onChange }: DateFieldProps) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <Input
        id={id}
        type="date"
        value={value}
        readOnly={pending}
        onChange={(event) => onChange(event.target.value)}
        {...describedBy(`${id}-error`, errors)}
      />
      <FieldError id={`${id}-error`} messages={errors} />
    </div>
  );
}

interface ChoiceFieldProps<T extends string> {
  id: string;
  label: string;
  value: T;
  labels: Record<T, string>;
  pending: boolean;
  errors: string[] | undefined;
  onChange: (value: T) => void;
}

function ChoiceField<T extends string>({ id, label, value, labels, pending, errors, onChange }: ChoiceFieldProps<T>) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <NativeSelect
        id={id}
        value={value}
        disabled={pending}
        onChange={(event) => onChange(event.target.value as T)}
        {...describedBy(`${id}-error`, errors)}
      >
        {(Object.keys(labels) as T[]).map((key) => (
          <option key={key} value={key}>
            {labels[key]}
          </option>
        ))}
      </NativeSelect>
      <FieldError id={`${id}-error`} messages={errors} />
    </div>
  );
}
