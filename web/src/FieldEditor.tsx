// Packet 100 (CF-03, CF-11, AT-55): the editor control of one custom field, for each of the nine
// types. The task page and the create form use it. The control holds a draft only. The server
// checks every value (packet 086), and the caller shows a refusal next to the control.
//
// - text, URL: one line. Long text: a text area. Number: the typed text. Date: a date input.
// - single-select: a list with "Not set". Multi-select: one checkbox for each active option.
// - checkbox: one checkbox. Person: the person picker (PersonPicker.tsx).
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { type Draft, type FieldShape, EMPTY_TEXT, REMOVED_OPTION, options } from "./customFields";
import type { PickerRecord } from "./peopleApi";
import { PersonPicker, type Send } from "./PersonPicker";
import type { FieldPerson } from "./taskApi";

export interface EditorField extends FieldShape {
  field_id: string;
  help_text: string | null;
}

interface FieldEditorProps {
  field: EditorField;
  // The ID prefix of the controls, unique on the page
  idBase: string;
  draft: Draft;
  onChange: (draft: Draft) => void;
  disabled: boolean;
  // The ID of the refusal text next to the control, when one shows
  errorId?: string;
  // The person picker: the record and the page rule of its searches
  record: PickerRecord | null;
  send: Send;
  stale?: () => boolean;
}

const INPUT_TYPES: Record<string, string> = { text: "text", url: "url", date: "date", number: "text" };

export function FieldEditor(props: FieldEditorProps) {
  const { field, idBase, draft, onChange, disabled, errorId } = props;
  const helpId = field.help_text ? `${idBase}-help` : undefined;
  const described = [helpId, errorId].filter((id) => id !== undefined).join(" ") || undefined;
  const control = {
    id: idBase,
    disabled,
    "aria-describedby": described,
    "aria-invalid": errorId !== undefined || undefined,
  };
  const label = <label htmlFor={idBase}>{field.label}</label>;
  const help = helpId !== undefined && (
    <p id={helpId} className="field-help">
      {field.help_text}
    </p>
  );
  if (field.type === "person") {
    return (
      <fieldset className="field" aria-describedby={described}>
        <legend>{field.label}</legend>
        {help}
        {props.record === null ? (
          <p>Choose a project or Operational first.</p>
        ) : (
          <PersonPicker
            field={field}
            idBase={idBase}
            record={props.record}
            chosen={draft as FieldPerson[]}
            onChange={onChange}
            disabled={disabled}
            send={props.send}
            stale={props.stale}
          />
        )}
      </fieldset>
    );
  }
  if (field.type === "multi_select") {
    const chosen = draft as string[];
    // Round 3 (spec 065 edge case): a stored option that the field no longer has stays visible as
    // a checked "(removed option)" row, so the user sees it and can clear it.
    const known = new Set(options(field).map((option) => option.id));
    const removed = chosen.filter((id) => !known.has(id));
    return (
      <fieldset className="field" aria-describedby={described}>
        <legend>{field.label}</legend>
        {help}
        {removed.map((id) => (
          <label key={id} className="check">
            <Checkbox
              disabled={disabled}
              checked
              onChange={() => onChange(chosen.filter((item) => item !== id))}
            />{" "}
            {REMOVED_OPTION}
          </label>
        ))}
        {options(field).map((option) => (
          <label key={option.id} className="check">
            <Checkbox
              disabled={disabled}
              checked={chosen.includes(option.id)}
              onChange={(event) =>
                onChange(
                  event.target.checked ? [...chosen, option.id] : chosen.filter((id) => id !== option.id),
                )
              }
            />{" "}
            {option.label}
          </label>
        ))}
      </fieldset>
    );
  }
  if (field.type === "checkbox") {
    return (
      <div className="field">
        <label className="check">
          <Checkbox {...control} checked={draft === true} onChange={(event) => onChange(event.target.checked)} />{" "}
          {field.label}
        </label>
        {help}
      </div>
    );
  }
  return (
    <div className="field">
      {label}
      {help}
      {field.type === "single_select" ? (
        <NativeSelect {...control} value={draft as string} onChange={(event) => onChange(event.target.value)}>
          <option value="">{EMPTY_TEXT}</option>
          {/* Round 3: a stored option that the field no longer has shows as a choice */}
          {draft !== "" && !options(field).some((option) => option.id === draft) && (
            <option value={draft as string}>{REMOVED_OPTION}</option>
          )}
          {options(field).map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </NativeSelect>
      ) : field.type === "long_text" ? (
        <Textarea {...control} value={draft as string} onChange={(event) => onChange(event.target.value)} />
      ) : (
        <Input
          {...control}
          type={INPUT_TYPES[field.type] ?? "text"}
          inputMode={field.type === "number" ? "decimal" : undefined}
          value={draft as string}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </div>
  );
}
