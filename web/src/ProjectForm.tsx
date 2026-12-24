// Packet 013: Create project (PR-02 C fields that packet 012 accepts, AC-05).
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
  VISIBILITY_LABELS,
  type Visibility,
} from "./labels";
import { type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { type Project, type ProjectCreateBody, createProject } from "./projectsApi";

const FIELDS = ["name", "description", "start_date", "target_date", "priority", "visibility"];

interface Values {
  name: string;
  description: string;
  start_date: string;
  target_date: string;
  priority: Priority;
  visibility: Visibility;
}

const INITIAL: Values = {
  name: "",
  description: "",
  start_date: "",
  target_date: "",
  priority: "medium",
  visibility: "organisation",
};

// The optional fields go into the body only when they hold a value. The server applies the
// defaults and checks every value.
function bodyOf(values: Values): ProjectCreateBody {
  const body: ProjectCreateBody = {
    name: values.name,
    priority: values.priority,
    visibility: values.visibility,
  };
  if (values.description !== "") body.description = values.description;
  if (values.start_date !== "") body.start_date = values.start_date;
  if (values.target_date !== "") body.target_date = values.target_date;
  return body;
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

  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    const session = currentSession();
    const result = await createProject(bodyOf(values), csrfToken);
    pendingRef.current = false;
    setPending(false);
    if (result.kind === "ok") {
      onCreated(result.data, session);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, FIELDS));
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
