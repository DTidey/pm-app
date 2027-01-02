// Packet 099 (spec 065 section f, "Administration screens"): one field form for both tiers. Create
// sends the packet 084 create route, edit sends the changed attributes with `If-Match`. The type
// and the person cardinality are set on create (CF-10: a change is a conversion, I3-19). The
// server checks every value. Each refusal shows next to its control (CF-11, AT-59).
import { type FormEvent, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { FieldError, describedBy } from "./FieldError";
import { FieldFlagControls } from "./FieldFlagControls";
import { FieldTypeSettings } from "./FieldTypeSettings";
import { type FieldDraft, createBody, draftOf, editBody, settingsOf } from "./fieldDraft";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FIELD_TYPES, TYPE_LABELS } from "./fieldLabels";
import {
  type FieldFailure,
  OPTION_REMOVAL_MESSAGE,
  fieldFailureMessage,
  limitMessage,
  settingsMessage,
} from "./fieldMessages";
import {
  type FieldDefinition,
  type FieldTier,
  type FieldType,
  type RecordType,
  type Send,
  createField,
  editField,
} from "./fieldsApi";

const FIELDS = ["label", "help_text", "type", "settings"];
const SUBMIT = "submit";

export interface FieldFormProps {
  tier: FieldTier;
  // Packet 172: the record type of a new field. An edit keeps the record type of its field.
  recordType: RecordType;
  projectId: string | null;
  // Edit mode when a field is given, else create mode.
  field?: FieldDefinition;
  send: Send;
  csrfToken: string;
  // Packet 051 round 3: the session of the write. The screen reloads only while it is current.
  onSaved: (field: FieldDefinition, session: SessionHandle | null) => void;
  onCancel: () => void;
  onSignedOut: OnSignedOut;
  onPendingChange: (pending: boolean) => void;
}

function errorsOf(result: FieldFailure, draft: FieldDraft, tier: FieldTier, recordType: RecordType): FieldErrors {
  if (result.kind === "invalid") {
    return fieldErrors(result.items, FIELDS);
  }
  if (result.kind === "field-refused" && result.problem === "field_settings_not_valid") {
    return { settings: [settingsMessage(draft.type, settingsOf(draft))] };
  }
  if (result.kind === "field-refused" && result.problem === "option_removal_not_allowed") {
    return { settings: [OPTION_REMOVAL_MESSAGE] };
  }
  if (result.kind === "conflict" && result.problem === "field_limit_reached") {
    return { [SUBMIT]: [limitMessage(tier, recordType)] };
  }
  return { [FORM_LEVEL]: [fieldFailureMessage(result, tier)] };
}

// The save of the form: one request at a time, then the server answer.
function useFieldSubmit(props: FieldFormProps, draft: FieldDraft) {
  const { tier, recordType, projectId, field, send, csrfToken, onSaved, onSignedOut, onPendingChange } = props;
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const request = () =>
    field === undefined
      ? createField(send, createBody(draft, tier, recordType, projectId), csrfToken)
      : editField(send, field, editBody(field, draft), csrfToken);
  const setBusy = (busy: boolean) => {
    pendingRef.current = busy;
    setPending(busy);
    onPendingChange(busy);
  };
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    setBusy(true);
    setErrors({});
    const session = currentSession();
    const result = await request();
    setBusy(false);
    if (result.kind === "ok") {
      onSaved(result.data, session);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else {
      setErrors(errorsOf(result, draft, tier, recordType));
    }
  };
  return { errors, pending, submit };
}

export function FieldForm(props: FieldFormProps) {
  const { tier, recordType, field, onCancel } = props;
  const [draft, setDraft] = useState<FieldDraft>(() => draftOf(field));
  const { errors, pending, submit } = useFieldSubmit(props, draft);
  const prefix = field === undefined ? `${tier}-field-create` : `${tier}-field-edit`;
  const title = field === undefined ? "Create field" : `Edit field ${field.label}`;
  const update = (patch: Partial<FieldDraft>) => setDraft((current) => ({ ...current, ...patch }));

  return (
    <form className="panel" aria-labelledby={`${prefix}-heading`} onSubmit={submit} noValidate>
      <h3 id={`${prefix}-heading`}>{title}</h3>
      <FieldError id={`${prefix}-error`} messages={errors[FORM_LEVEL]} />
      <FieldBasics prefix={prefix} draft={draft} editing={field !== undefined} errors={errors} onChange={update} />
      <FieldTypeSettings prefix={prefix} draft={draft} editing={field !== undefined} errors={errors.settings} onChange={update} />
      <FieldFlagControls
        prefix={prefix}
        tier={tier}
        recordType={field?.record_type ?? recordType}
        draft={draft}
        onChange={update}
      />
      <FieldError id={`${prefix}-submit-error`} messages={errors[SUBMIT]} />
      <div className="actions">
        <Button type="submit" disabled={pending} {...describedBy(`${prefix}-submit-error`, errors[SUBMIT])}>
          {field === undefined ? "Create" : "Save"}
        </Button>
        <Button variant="outline" type="button" onClick={onCancel} disabled={pending}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

interface FieldBasicsProps {
  prefix: string;
  draft: FieldDraft;
  editing: boolean;
  errors: FieldErrors;
  onChange: (patch: Partial<FieldDraft>) => void;
}

// Label, type and help text. The type is fixed after create: the select is disabled.
function FieldBasics({ prefix, draft, editing, errors, onChange }: FieldBasicsProps) {
  return (
    <>
      <div className="field">
        <Label htmlFor={`${prefix}-label`}>Label</Label>
        <Input
          id={`${prefix}-label`}
          value={draft.label}
          required
          onChange={(e) => onChange({ label: e.target.value })}
          {...describedBy(`${prefix}-label-error`, errors.label)}
        />
        <FieldError id={`${prefix}-label-error`} messages={errors.label} />
      </div>
      <div className="field">
        <Label htmlFor={`${prefix}-type`}>Type</Label>
        <NativeSelect
          id={`${prefix}-type`}
          value={draft.type}
          disabled={editing}
          aria-describedby={editing ? `${prefix}-type-note` : undefined}
          onChange={(e) => onChange({ type: e.target.value as FieldType })}
        >
          {FIELD_TYPES.map((type) => (
            <NativeSelectOption key={type} value={type}>
              {TYPE_LABELS[type]}
            </NativeSelectOption>
          ))}
        </NativeSelect>
        {editing && <p id={`${prefix}-type-note`}>The type is set when the field is created.</p>}
        <FieldError id={`${prefix}-type-error`} messages={errors.type} />
      </div>
      <div className="field">
        <Label htmlFor={`${prefix}-help`}>Help text (optional)</Label>
        <Textarea
          id={`${prefix}-help`}
          value={draft.helpText}
          onChange={(e) => onChange({ helpText: e.target.value })}
          {...describedBy(`${prefix}-help-error`, errors.help_text)}
        />
        <FieldError id={`${prefix}-help-error`} messages={errors.help_text} />
      </div>
    </>
  );
}
