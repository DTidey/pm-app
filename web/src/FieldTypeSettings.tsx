// Packet 099: the settings of the chosen type (packet 084 `registry.SETTINGS`). Select options,
// number decimal places and unit, or the person cardinality. A refusal of the settings shows here.
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";

import type { FieldDraft } from "./fieldDraft";
import { FieldError, describedBy } from "./FieldError";
import { DECIMAL_PLACES_MAX, isSelect } from "./fieldLabels";
import type { Cardinality } from "./fieldsApi";
import { FieldOptions } from "./FieldOptions";

interface FieldTypeSettingsProps {
  prefix: string;
  draft: FieldDraft;
  editing: boolean;
  errors: string[] | undefined;
  onChange: (patch: Partial<FieldDraft>) => void;
}

const PLACES = Array.from({ length: DECIMAL_PLACES_MAX + 1 }, (_, places) => places);

export function FieldTypeSettings({ prefix, draft, editing, errors, onChange }: FieldTypeSettingsProps) {
  if (isSelect(draft.type)) {
    return <FieldOptions prefix={prefix} options={draft.options} errors={errors} onChange={(options) => onChange({ options })} />;
  }
  if (draft.type === "number") {
    return <NumberSettings prefix={prefix} draft={draft} errors={errors} onChange={onChange} />;
  }
  if (draft.type === "person") {
    return <PersonSettings prefix={prefix} draft={draft} editing={editing} errors={errors} onChange={onChange} />;
  }
  return <FieldError id={`${prefix}-settings-error`} messages={errors} />;
}

function NumberSettings({ prefix, draft, errors, onChange }: Omit<FieldTypeSettingsProps, "editing">) {
  const errorId = `${prefix}-settings-error`;
  return (
    <>
      <div className="field">
        <Label htmlFor={`${prefix}-places`}>Decimal places</Label>
        <NativeSelect
          id={`${prefix}-places`}
          value={String(draft.decimalPlaces)}
          onChange={(e) => onChange({ decimalPlaces: Number(e.target.value) })}
        >
          {PLACES.map((places) => (
            <NativeSelectOption key={places} value={String(places)}>
              {places}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      <div className="field">
        <Label htmlFor={`${prefix}-unit`}>Unit (optional)</Label>
        <Input
          id={`${prefix}-unit`}
          value={draft.unit}
          onChange={(e) => onChange({ unit: e.target.value })}
          {...describedBy(errorId, errors)}
        />
        <FieldError id={errorId} messages={errors} />
      </div>
    </>
  );
}

// CF-16 (C, DEC-28.3): single or multiple, set on create. Single to multiple is a conversion.
function PersonSettings({ prefix, draft, editing, errors, onChange }: FieldTypeSettingsProps) {
  const errorId = `${prefix}-settings-error`;
  const note = editing ? `${prefix}-cardinality-note` : undefined;
  return (
    <div className="field">
      <Label htmlFor={`${prefix}-cardinality`}>People</Label>
      <NativeSelect
        id={`${prefix}-cardinality`}
        value={draft.cardinality}
        disabled={editing}
        aria-describedby={[note, errors?.length ? errorId : undefined].filter(Boolean).join(" ") || undefined}
        onChange={(e) => onChange({ cardinality: e.target.value as Cardinality })}
      >
        <NativeSelectOption value="single">One person</NativeSelectOption>
        <NativeSelectOption value="multiple">Several people (at most 20)</NativeSelectOption>
      </NativeSelect>
      {editing && <p id={note}>This choice is set when the field is created.</p>}
      <FieldError id={errorId} messages={errors} />
    </div>
  );
}
