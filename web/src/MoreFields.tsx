// Packet 100 (DEC-52.11, CF-05, KX-06): the "More fields" section of the create form. It is closed
// by default. It offers the active custom fields of the task that the creator can write: the
// organisation task fields, and the project custom fields of the chosen project after the user
// chooses it. No field is required, so quick creation with the KX-06 inputs alone still works.
//
// The fields come from `GET /api/v1/fields` (packet 084), which returns only the fields that the
// actor can read. A person field searches through the picker of a new task: the project, or a new
// operational task (packet 102). The server checks every value of the create (packet 086).
import { useEffect, useState } from "react";

import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { buttonVariants } from "@/components/ui/button";

import { type ApiResult, type FieldProblem, type OnSignedOut, requestJson } from "./api";
import { type Draft, draftOf, filled, valueOf, valueRule } from "./customFields";
import { type EditorField, FieldEditor } from "./FieldEditor";
import type { FieldDefinition } from "./fieldsApi";
import type { PickerRecord } from "./peopleApi";

export type Drafts = Record<string, Draft>;

// The record of the create: a project, an operational task, or no choice yet (null).
export type CreateRecord = { projectId: string } | { operational: true } | null;

function editorField(field: FieldDefinition): EditorField {
  return {
    field_id: field.id,
    key: field.key,
    label: field.label,
    help_text: field.help_text,
    type: field.type,
    settings: field.settings as Record<string, unknown>,
  };
}

function fieldsPath(record: CreateRecord): string {
  const project = record !== null && "projectId" in record ? `&project_id=${encodeURIComponent(record.projectId)}` : "";
  return `/api/v1/fields?record_type=task${project}`;
}

// The fields that the form offers for the record, null while they load. Organisation fields come
// first, then the fields of the chosen project, each in display order (KX-07 order of packet 086).
// `opens` counts the opens of the section. It is 0 until the first open, so quick creation sends
// no field read. Each open reads again, so a failed read can be tried again.
export interface CreateFields {
  fields: EditorField[] | null;
  failed: boolean;
}

export function useCreateFields(record: CreateRecord, opens: number, onSignedOut: OnSignedOut): CreateFields {
  const path = fieldsPath(record);
  const projectId = record !== null && "projectId" in record ? record.projectId : null;
  const [loaded, setLoaded] = useState<{ path: string; fields: EditorField[] | null } | null>(null);
  // A read for another record shows no field until it answers. The form then holds Create, so
  // no filled value disappears unseen from the create (TaskForm.tsx).
  useEffect(() => {
    if (opens === 0) {
      return undefined;
    }
    let current = true;
    void requestJson<{ items: FieldDefinition[] }>(path, { interaction: "user" }).then(
      (result: ApiResult<{ items: FieldDefinition[] }>) => {
        if (!current) {
          return;
        }
        if (result.kind === "signed-out") {
          onSignedOut(result.reason);
          return;
        }
        if (result.kind !== "ok") {
          setLoaded({ path, fields: null });
          return;
        }
        const offered = result.data.items.filter(
          (field) => field.state === "active" && (field.tier === "organisation" || field.project_id === projectId),
        );
        const order = (field: FieldDefinition) => (field.tier === "organisation" ? 0 : 1);
        offered.sort((a, b) => order(a) - order(b) || a.display_order - b.display_order || a.id.localeCompare(b.id));
        setLoaded({ path, fields: offered.map(editorField) });
      },
    );
    return () => {
      current = false;
    };
  }, [path, projectId, opens, onSignedOut]);
  if (loaded?.path !== path) {
    return { fields: null, failed: false }; // loading, or never opened (`opens` 0)
  }
  return { fields: loaded.fields, failed: loaded.fields === null };
}

// True when a draft holds a value of any form. The create form then waits for the field list.
export function anyDraft(drafts: Drafts): boolean {
  return Object.values(drafts).some((draft) =>
    typeof draft === "boolean" ? draft : Array.isArray(draft) ? draft.length > 0 : draft !== "",
  );
}

// Round 2 (01 section 12.1): Create waits while the fields of the opened section load, and after
// a failed read while a filled value cannot show. A value never drops from the create unseen.
export function holdsCreate(loaded: CreateFields, opens: number, drafts: Drafts): boolean {
  if (opens === 0 || loaded.fields !== null) {
    return false;
  }
  return !loaded.failed || anyDraft(drafts);
}

// The values of the filled drafts of the offered fields, or undefined when none is filled.
export function createValues(fields: EditorField[], drafts: Drafts): Record<string, unknown> | undefined {
  const values: Record<string, unknown> = {};
  for (const field of fields) {
    if (filled(field, drafts[field.key])) {
      values[field.key] = valueOf(field, drafts[field.key]);
    }
  }
  return Object.keys(values).length === 0 ? undefined : values;
}

// The message of a value refusal of the create, next to the field that it names.
export function createRefusal(problem: FieldProblem, field: EditorField | undefined): string {
  if (problem === "field_value_not_valid" && field !== undefined) {
    return `The value is not valid for ${field.label}. ${valueRule(field)}`;
  }
  return "This field is not available for this task. Clear its value and try again.";
}

interface MoreFieldsProps {
  loaded: CreateFields;
  record: CreateRecord;
  drafts: Drafts;
  onChange: (key: string, draft: Draft) => void;
  errors: Record<string, string>;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  disabled: boolean;
}

export const FIELDS_LOADING = "Loading the fields. Create waits for them.";
// Round 3: the text next to Create after a failed read while a filled value cannot show
export const FIELDS_FAILED =
  "The fields could not be loaded, so your field values cannot show. Try again, or discard the field values to create without them.";

function loadText({ fields, failed }: CreateFields): string {
  if (failed) {
    return "The fields could not be loaded. Close and open More fields, or use Try again next to Create.";
  }
  if (fields === null) {
    return FIELDS_LOADING;
  }
  return fields.length === 0 ? "No more fields for this task." : "";
}

export function MoreFields({ loaded, record, drafts, onChange, errors, open, onOpenChange, disabled }: MoreFieldsProps) {
  const pickerRecord: PickerRecord | null = record;
  const fields = loaded.fields ?? [];
  return (
    <Collapsible open={open} onOpenChange={onOpenChange} className="more-fields">
      <CollapsibleTrigger className={buttonVariants({ variant: "outline", size: "sm" })}>
        More fields
      </CollapsibleTrigger>
      <CollapsibleContent keepMounted hidden={!open}>
        <p role="status">{open ? loadText(loaded) : ""}</p>
        {fields.map((field) => {
          const id = `create-field-${field.key}`;
          const error = errors[field.key];
          return (
            <div key={field.key}>
              <FieldEditor
                field={field}
                idBase={id}
                draft={drafts[field.key] ?? draftOf(field, null)}
                onChange={(draft) => onChange(field.key, draft)}
                disabled={disabled}
                errorId={error === undefined ? undefined : `${id}-error`}
                record={pickerRecord}
                send={(call) => call()}
              />
              {error !== undefined && (
                <p id={`${id}-error`} role="alert" className="field-error">
                  {error}
                </p>
              )}
            </div>
          );
        })}
      </CollapsibleContent>
    </Collapsible>
  );
}
