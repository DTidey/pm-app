// Packet 013: Create project (PR-02 C fields that packet 012 accepts, AC-05).
// Packet 154 (PR-02, PR-05): an optional first RAG rating. Not rated is the default and sends no
// rating (DEC-62.11). A colour needs a reason, and the form sends both together.
// Packet 172 (spec 147 section f, CF-05): the organisation project fields (RecordCreateFields).
import { type FormEvent, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import {
  PRIORITY_LABELS,
  type Priority,
  RAG_LABELS,
  type RagRating,
  VISIBILITY_LABELS,
  type Visibility,
} from "./labels";
import { type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { type Project, type ProjectCreateBody, RAG_REASON_MAX, createProject, textLength } from "./projectsApi";
import { type NewRecord, RecordCreateFields, useRecordCreateFields } from "./RecordCreateFields";

const NEW_PROJECT: NewRecord = { recordType: "project" };

const FIELDS = ["name", "description", "start_date", "target_date", "priority", "visibility", "rag", "rag_reason"];

interface Values {
  name: string;
  description: string;
  start_date: string;
  target_date: string;
  priority: Priority;
  visibility: Visibility;
  rag: RagRating;
  rag_reason: string;
}

const INITIAL: Values = {
  name: "",
  description: "",
  start_date: "",
  target_date: "",
  priority: "medium",
  visibility: "organisation",
  rag: "not_rated",
  rag_reason: "",
};

// The optional fields go into the body only when they hold a value. The server applies the
// defaults and checks every value.
function bodyOf(values: Values, customValues: Record<string, unknown> | undefined): ProjectCreateBody {
  const body: ProjectCreateBody = {
    name: values.name,
    priority: values.priority,
    visibility: values.visibility,
  };
  if (customValues !== undefined) body.custom_values = customValues;
  if (values.description !== "") body.description = values.description;
  if (values.start_date !== "") body.start_date = values.start_date;
  if (values.target_date !== "") body.target_date = values.target_date;
  if (values.rag !== "not_rated") {
    body.rag = values.rag;
    body.rag_reason = values.rag_reason;
  }
  return body;
}

// Packet 154: a colour needs a nonblank reason of at most 500 characters. Nothing is cut.
function ragErrors(values: Values): FieldErrors {
  if (values.rag === "not_rated") {
    return {};
  }
  if (values.rag_reason.trim() === "") {
    return { rag_reason: ["Enter a reason for the rating."] };
  }
  const over = textLength(values.rag_reason) - RAG_REASON_MAX;
  return over > 0 ? { rag_reason: [`The reason is too long. Remove ${over} ${over === 1 ? "character" : "characters"}.`] } : {};
}

interface ProjectFormProps {
  csrfToken: string;
  // Packet 051 round 3: the session of the write. The list reloads only while it is current.
  onCreated: (project: Project, session: SessionHandle | null) => void;
  onCancel: () => void;
  onSignedOut: OnSignedOut;
}

export function ProjectForm({ csrfToken, onCreated, onCancel, onSignedOut }: ProjectFormProps) {
  const [values, setValues] = useState<Values>(INITIAL);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const fields = useRecordCreateFields(NEW_PROJECT, onSignedOut);

  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    const local = ragErrors(values);
    const fieldsReady = fields.check();
    if (Object.keys(local).length > 0 || !fieldsReady) {
      setErrors(local);
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    const session = currentSession();
    const result = await createProject(bodyOf(values, fields.values()), csrfToken);
    pendingRef.current = false;
    setPending(false);
    if (result.kind === "ok") {
      onCreated(result.data, session);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, FIELDS));
    } else if (result.kind === "field-refused") {
      const message = fields.refused(result.key, result.problem);
      setErrors(message === null ? {} : { [FORM_LEVEL]: [message] });
    } else if (result.kind === "forbidden") {
      setErrors({ [FORM_LEVEL]: ["You cannot create a project."] });
    } else {
      setErrors({ [FORM_LEVEL]: ["The request failed. Try again."] });
    }
  };

  return (
    <form className="panel" aria-labelledby="project-form-heading" onSubmit={submit} noValidate>
      <h3 id="project-form-heading">Create project</h3>
      <FieldError id="project-form-error" messages={errors[FORM_LEVEL]} />
      <div className="field">
        <label htmlFor="project-name">Name</label>
        <Input
          id="project-name"
          value={values.name}
          required
          onChange={(e) => set("name", e.target.value)}
          {...describedBy("project-name-error", errors.name)}
        />
        <FieldError id="project-name-error" messages={errors.name} />
      </div>
      <div className="field">
        <label htmlFor="project-description">Description (optional)</label>
        <Textarea
          id="project-description"
          value={values.description}
          onChange={(e) => set("description", e.target.value)}
          {...describedBy("project-description-error", errors.description)}
        />
        <FieldError id="project-description-error" messages={errors.description} />
      </div>
      <div className="field">
        <label htmlFor="project-start">Start date (optional)</label>
        <Input
          id="project-start"
          type="date"
          value={values.start_date}
          onChange={(e) => set("start_date", e.target.value)}
          {...describedBy("project-start-error", errors.start_date)}
        />
        <FieldError id="project-start-error" messages={errors.start_date} />
      </div>
      <div className="field">
        <label htmlFor="project-target">Target date (optional)</label>
        <Input
          id="project-target"
          type="date"
          value={values.target_date}
          onChange={(e) => set("target_date", e.target.value)}
          {...describedBy("project-target-error", errors.target_date)}
        />
        <FieldError id="project-target-error" messages={errors.target_date} />
      </div>
      <div className="field">
        <label htmlFor="project-priority">Priority</label>
        <NativeSelect
          id="project-priority"
          value={values.priority}
          onChange={(e) => set("priority", e.target.value as Priority)}
          {...describedBy("project-priority-error", errors.priority)}
        >
          {Object.entries(PRIORITY_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </NativeSelect>
        <FieldError id="project-priority-error" messages={errors.priority} />
      </div>
      <div className="field">
        <label htmlFor="project-visibility">Visibility</label>
        <NativeSelect
          id="project-visibility"
          value={values.visibility}
          onChange={(e) => set("visibility", e.target.value as Visibility)}
          {...describedBy("project-visibility-error", errors.visibility)}
        >
          {Object.entries(VISIBILITY_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </NativeSelect>
        <FieldError id="project-visibility-error" messages={errors.visibility} />
      </div>
      <RagFields values={values} errors={errors} set={set} />
      <RecordCreateFields idPrefix="project-create-field" state={fields} disabled={pending} />
      <div className="actions">
        {/* Packet 105 (spec 063 item 1): inactive, not disabled, during the create, so the focused
            button keeps the focus. The submit ignores a second press (pendingRef). */}
        <Button type="submit" aria-disabled={pending || undefined}>
          Create
        </Button>
        {/* Round 2: a pending create keeps its form, so a late answer cannot close a newer one. */}
        <Button variant="outline" type="button" onClick={onCancel} disabled={pending}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

interface RagFieldsProps {
  values: Values;
  errors: FieldErrors;
  set: <K extends keyof Values>(key: K, value: Values[K]) => void;
}

// Packet 154: the rating, and its reason when the rating is a colour.
function RagFields({ values, errors, set }: RagFieldsProps) {
  return (
    <>
      <div className="field">
        <label htmlFor="project-rag">RAG rating (optional)</label>
        <NativeSelect
          id="project-rag"
          value={values.rag}
          onChange={(e) => set("rag", e.target.value as RagRating)}
          {...describedBy("project-rag-error", errors.rag)}
        >
          {(Object.keys(RAG_LABELS) as RagRating[]).map((key) => (
            <option key={key} value={key}>
              {RAG_LABELS[key]}
            </option>
          ))}
        </NativeSelect>
        <FieldError id="project-rag-error" messages={errors.rag} />
      </div>
      {values.rag !== "not_rated" && (
        <div className="field">
          <label htmlFor="project-rag-reason">Reason for the rating</label>
          <Textarea
            id="project-rag-reason"
            value={values.rag_reason}
            onChange={(e) => set("rag_reason", e.target.value)}
            {...describedBy("project-rag-reason-error", errors.rag_reason)}
          />
          <p className="text-sm text-muted-foreground">
            {textLength(values.rag_reason)} of {RAG_REASON_MAX} characters
          </p>
          <FieldError id="project-rag-reason-error" messages={errors.rag_reason} />
        </div>
      )}
    </>
  );
}
