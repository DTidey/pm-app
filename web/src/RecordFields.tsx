// Packet 168 (I4-15b of spec 147 section f, CF-05, CF-06, AT-54, AT-56): the custom field section
// of the project page and of a risk/issue. It lists the readable active fields that the server
// returns (`custom_values`), in their order: organisation fields, then the project custom fields
// of a risk/issue. A Portfolio viewer gets no "Contributors only" field from the server, so the
// section shows none (AC-25 rule 10). With no field, the section is absent.
//
// A writer edits one field at a time through `FieldEditor.tsx`. The caller saves the value with
// `If-Match` on the record revision. A refusal shows next to the editor, and the editor keeps the
// draft. A required field (CF-05) that is empty names itself in the refusal of any save.
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { type Draft, EMPTY_TEXT, displayValue, draftOf, valueOf, valueRule } from "./customFields";
import { FieldEditor } from "./FieldEditor";
import type { PickerRecord } from "./peopleApi";
import type { Send } from "./PersonPicker";
import type { FieldValue } from "./taskApi";

// The value response of packet 168 (`RecordFieldValue`): a task field value with the CF-05 flag.
export interface RecordFieldValue extends FieldValue {
  required_on_create: boolean;
}

export const RECORD_FIELD_CONFLICT =
  "This record changed while you edited the field. The current value is shown. Your value is kept. " +
  "Save again to replace the current value.";
export const REQUIRED_NOTE = "Required";

export interface RecordWrite {
  // The save of one value. It resolves with the answer of the write.
  save: (values: Record<string, unknown>) => Promise<ApiResult<unknown>>;
  onSaved: (saved: unknown, session: SessionHandle | null) => void;
  // A refusal that can mean the record changed: the caller reads it again.
  onStale: () => void;
  onSignedOut: OnSignedOut;
}

interface RecordFieldsProps {
  // The ID prefix of the section, unique on the page, for example "project-field"
  idPrefix: string;
  fields: RecordFieldValue[];
  writer: boolean;
  record: PickerRecord;
  write: RecordWrite;
  // The heading level in the page outline: 3 on the project page, 5 in the risk/issue detail
  level: 3 | 5;
}

export function RecordFields({ idPrefix, fields, writer, record, write, level }: RecordFieldsProps) {
  const [editing, setEditing] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  if (fields.length === 0) {
    return null;
  }
  const headingId = `${idPrefix}-heading`;
  const Heading = level === 3 ? "h3" : "h5";
  return (
    <section aria-labelledby={headingId} className="task-fields">
      <Heading id={headingId}>Fields</Heading>
      <p role="status">{notice}</p>
      <dl>
        {fields.map((field) => (
          <div className="task-field" key={field.key}>
            <dt>
              {field.label}
              {field.required_on_create && <span className="field-help">{` (${REQUIRED_NOTE})`}</span>}
            </dt>
            <dd>
              {field.help_text && <p className="field-help">{field.help_text}</p>}
              <p className="field-value">{displayValue(field, field.value, field.people) ?? EMPTY_TEXT}</p>
              {writer && editing !== field.key && (
                <Button
                  variant="outline"
                  size="xs"
                  type="button"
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
                  field={field}
                  fields={fields}
                  idBase={`${idPrefix}-${field.key}`}
                  record={record}
                  write={write}
                  onClose={(text) => {
                    setEditing(null);
                    setNotice(text);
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

// The refusal of a value write, next to the editor. CF-05: a required field that the save leaves
// empty is named, also when it is another field.
export function refusalText(result: ApiResult<unknown>, field: RecordFieldValue, fields: RecordFieldValue[]): string {
  switch (result.kind) {
    case "field-refused": {
      if (result.problem !== "field_value_not_valid") {
        return "This field is not available on this record. Nothing was saved.";
      }
      if (result.key === undefined || result.key === field.key) {
        return `The value is not valid for ${field.label}. ${valueRule(field)} Nothing was saved.`;
      }
      const other = fields.find((item) => item.key === result.key);
      return `${other?.label ?? "A required field"} needs a value first. Nothing was saved.`;
    }
    case "conflict":
      return RECORD_FIELD_CONFLICT;
    case "forbidden":
      return "You cannot edit the fields of this record now. Nothing was saved.";
    case "invalid":
      return result.items.map((item) => item.msg).join(" ") || "The value is not valid. Nothing was saved.";
    default:
      return "The save failed. Try again.";
  }
}

interface ValueFormProps {
  field: RecordFieldValue;
  fields: RecordFieldValue[];
  idBase: string;
  record: PickerRecord;
  write: RecordWrite;
  onClose: (notice: string) => void;
}

function ValueForm({ field, fields, idBase, record, write, onClose }: ValueFormProps) {
  const [draft, setDraft] = useState<Draft>(() => draftOf(field, field.value, field.people));
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const errorId = error === "" ? undefined : `${idBase}-error`;
  const send: Send = async (call) => {
    const result = await call();
    if (result.kind === "signed-out") {
      write.onSignedOut(result.reason);
      return null;
    }
    return result;
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending) {
      return;
    }
    setPending(true);
    setError("");
    const session = currentSession();
    const result = await write.save({ [field.key]: valueOf(field, draft) });
    if (!mounted.current) {
      return;
    }
    setPending(false);
    if (result.kind === "ok") {
      write.onSaved(result.data, session);
      onClose("Saved.");
      return;
    }
    if (result.kind === "signed-out") {
      write.onSignedOut(result.reason);
      return;
    }
    if (result.kind === "conflict" || result.kind === "forbidden") {
      write.onStale();
    }
    setError(refusalText(result, field, fields));
  };

  return (
    <form className="panel field-form" aria-label={`Set ${field.label}`} onSubmit={(event) => void submit(event)}>
      {pending && <p role="status">Saving.</p>}
      <FieldEditor
        field={field}
        idBase={idBase}
        draft={draft}
        onChange={setDraft}
        disabled={pending}
        errorId={errorId}
        record={record}
        send={send}
      />
      {errorId !== undefined && (
        <p id={errorId} role="alert" className="field-error">
          {error}
        </p>
      )}
      <div className="actions">
        <Button type="submit" size="sm" disabled={pending}>
          Save
        </Button>
        <Button variant="outline" size="sm" type="button" disabled={pending} onClick={() => onClose("")}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
