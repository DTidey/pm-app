// Packet 172 (spec 147 section f, I4-16b, CF-05, CF-09, AT-56): the custom fields of the project
// create form and of the risk/issue create Dialog. The section reads the active fields of the new
// record when the form opens: the organisation project fields, or the organisation risk/issue
// fields and the project custom fields on risks/issues of the project. Each field shows with
// `FieldEditor.tsx`. A field that is "required when created" has "(required)" in its label.
//
// A create before the fields show sends no value: no field shows, so no value is lost, and the
// server decides. A required field without a value stops the create locally.
// The server checks every create again: its refusal shows next to the field that it names. A
// refusal that names a field the form does not show reads the fields again (a field became
// required, or left, after the form opened).
import { useCallback, useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut, requestJson } from "./api";
import { type Draft, draftOf, filled, valueOf, valueRule } from "./customFields";
import { type EditorField, FieldEditor } from "./FieldEditor";
import type { FieldDefinition } from "./fieldsApi";
import type { PickerRecord } from "./peopleApi";
import type { Send } from "./PersonPicker";

// The record of the create: a new project, or a new risk/issue of the project.
export type NewRecord = { recordType: "project" } | { recordType: "risk_issue"; projectId: string };

export interface CreateField extends EditorField {
  // The label without the "(required)" mark, for the messages
  name: string;
  required: boolean;
}

export const CREATE_FIELDS_LOADING = "Loading the fields.";
export const CREATE_FIELDS_FAILED = "The fields could not be loaded. Create sends no field value.";
export const CREATE_FIELDS_CHANGED = "The fields changed. Check the fields and try again.";

const NOUNS = { project: "project", risk_issue: "risk or issue" };

function fieldsPath(record: NewRecord): string {
  const project = record.recordType === "risk_issue" ? `&project_id=${encodeURIComponent(record.projectId)}` : "";
  return `/api/v1/fields?record_type=${record.recordType}${project}&state=active`;
}

function pickerRecord(record: NewRecord): PickerRecord {
  return record.recordType === "project" ? { newProject: true } : { newRiskIssueIn: record.projectId };
}

// CF-09: active fields only. Organisation fields first, then the project custom fields of this
// project, each in display order.
function offered(items: FieldDefinition[], recordType: NewRecord["recordType"], projectId: string | null): CreateField[] {
  const own = items.filter(
    (field) =>
      field.state === "active" &&
      field.record_type === recordType &&
      (field.tier === "organisation" || (projectId !== null && field.project_id === projectId)),
  );
  const order = (field: FieldDefinition) => (field.tier === "organisation" ? 0 : 1);
  own.sort((a, b) => order(a) - order(b) || a.display_order - b.display_order || a.id.localeCompare(b.id));
  return own.map((field) => ({
    field_id: field.id,
    key: field.key,
    name: field.label,
    label: field.required_on_create ? `${field.label} (required)` : field.label,
    help_text: field.help_text,
    type: field.type,
    settings: field.settings as Record<string, unknown>,
    required: field.required_on_create,
  }));
}

// A required checkbox always holds a value: unchecked is false. An optional checkbox holds one only
// when it is ticked, as every other optional type holds one only when it is filled.
function holdsValue(field: CreateField, draft: Draft | undefined): boolean {
  return (field.type === "checkbox" && field.required) || filled(field, draft);
}

function requiredText(field: CreateField, record: NewRecord): string {
  return `Enter a value for ${field.name}. It is required when a ${NOUNS[record.recordType]} is created.`;
}

// The field section state of one create form. `enabled` false: a Dialog of another action, which
// reads no field.
export function useRecordCreateFields(record: NewRecord, onSignedOut: OnSignedOut, enabled = true) {
  const path = fieldsPath(record);
  const { recordType } = record;
  const projectId = record.recordType === "risk_issue" ? record.projectId : null;
  const [reads, setReads] = useState(0);
  const [loaded, setLoaded] = useState<{ path: string; reads: number; fields: CreateField[] | null } | null>(null);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  useEffect(() => {
    if (!enabled) {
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
        const fields = result.kind === "ok" ? offered(result.data.items, recordType, projectId) : null;
        setLoaded({ path, reads, fields });
      },
    );
    return () => {
      current = false;
    };
  }, [enabled, path, recordType, projectId, reads, onSignedOut]);
  const current = loaded?.path === path && loaded.reads === reads ? loaded : null;
  const fields = current?.fields ?? null;
  const reload = useCallback(() => setReads((count) => count + 1), []);
  // A people search that ends the session signs out, as `RecordFields.tsx` does.
  const send: Send = useCallback(
    async (call) => {
      const result = await call();
      if (result.kind === "signed-out") {
        onSignedOut(result.reason);
        return null;
      }
      return result;
    },
    [onSignedOut],
  );
  const picker = useMemo(
    () => pickerRecord(projectId === null ? { recordType: "project" } : { recordType: "risk_issue", projectId }),
    [projectId],
  );

  const setDraft = (key: string, draft: Draft) => {
    setDrafts((before) => ({ ...before, [key]: draft }));
    setErrors((before) => Object.fromEntries(Object.entries(before).filter(([name]) => name !== key)));
  };

  // The local CF-05 check. True when the create can go.
  const check = (): boolean => {
    const missing = (fields ?? []).filter((field) => field.required && !holdsValue(field, drafts[field.key]));
    setErrors(Object.fromEntries(missing.map((field) => [field.key, requiredText(field, record)])));
    return missing.length === 0;
  };

  // The values of the create, or undefined when no field holds one.
  const values = (): Record<string, unknown> | undefined => {
    const out: Record<string, unknown> = {};
    for (const field of fields ?? []) {
      const draft = drafts[field.key] ?? draftOf(field, null);
      if (holdsValue(field, draft)) {
        out[field.key] = valueOf(field, draft);
      }
    }
    return Object.keys(out).length === 0 ? undefined : out;
  };

  // A field refusal of the server. It returns the form message, or null when the message shows
  // next to a field.
  const refused = (key: string | undefined, problem: string): string | null => {
    const field = (fields ?? []).find((item) => item.key === key);
    if (field === undefined || problem !== "field_value_not_valid") {
      reload();
      return CREATE_FIELDS_CHANGED;
    }
    const text = field.required && !holdsValue(field, drafts[field.key])
      ? requiredText(field, record)
      : `The value is not valid for ${field.name}. ${valueRule(field)}`;
    setErrors({ [field.key]: text });
    return null;
  };

  return {
    fields,
    failed: current !== null && current.fields === null,
    loading: current === null,
    drafts,
    errors,
    setDraft,
    check,
    values,
    refused,
    reload,
    picker,
    send,
  };
}

export type RecordCreateState = ReturnType<typeof useRecordCreateFields>;

interface RecordCreateFieldsProps {
  // The ID prefix of the controls, unique on the page
  idPrefix: string;
  state: RecordCreateState;
  disabled: boolean;
}

export function RecordCreateFields({ idPrefix, state, disabled }: RecordCreateFieldsProps) {
  const { fields, failed, loading, drafts, errors, setDraft, reload, picker, send } = state;
  if (failed) {
    return (
      <div className="field">
        <p role="alert">{CREATE_FIELDS_FAILED}</p>
        <Button variant="outline" size="sm" type="button" onClick={reload}>
          Try again
        </Button>
      </div>
    );
  }
  if (loading || fields === null) {
    return <p role="status">{CREATE_FIELDS_LOADING}</p>;
  }
  if (fields.length === 0) {
    return null;
  }
  return (
    <fieldset className="field">
      <legend>Fields</legend>
      {fields.map((field) => {
        const id = `${idPrefix}-${field.key}`;
        const error = errors[field.key];
        return (
          <div key={field.key}>
            <FieldEditor
              field={field}
              idBase={id}
              draft={drafts[field.key] ?? draftOf(field, null)}
              onChange={(draft) => setDraft(field.key, draft)}
              disabled={disabled}
              errorId={error === undefined ? undefined : `${id}-error`}
              record={picker}
              send={send}
            />
            {error !== undefined && (
              <p id={`${id}-error`} role="alert" className="field-error">
                {error}
              </p>
            )}
          </div>
        );
      })}
    </fieldset>
  );
}
