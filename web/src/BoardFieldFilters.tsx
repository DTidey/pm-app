// Packet 109 (I3-17, CF-13, KX-03, AT-61, AT-99): the custom field filter controls of the board
// filter bar, one for each active filterable field that the board offers:
// - single-select and multi-select: one checkbox for each option, OR within the field
// - checkbox: Any value, Yes or No
// - date and number: an inclusive range, From and To. It applies with its Set button or Enter, as
//   the text does, and stays in page memory (DEC-29.5)
// - person: the person picker of packets 094 and 102 (AC-26 rule 8). The project board searches
//   with its project, the team board as for a new operational task. A refusal says that the user
//   cannot choose people for this field.
// Different fields combine with AND. At most 10 custom field filters (Decision 13): at the limit,
// a field without a filter is disabled and says why.
import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";

import type { BoardTarget } from "./boardApi";
import {
  FIELD_FILTERS_MAX,
  type FieldFilterPart,
  type FieldRange,
  RANGE_TYPES,
  filterKeys,
  filterableFields,
  withRange,
  withValues,
} from "./boardFieldFilters";
import type { FieldDefinition } from "./fieldsApi";
import { PersonPicker, type Send } from "./PersonPicker";
import { fieldLabel } from "./SortControl";
import type { FieldPerson } from "./taskApi";

interface BoardFieldFiltersProps<T extends FieldFilterPart> {
  target: BoardTarget;
  fields: FieldDefinition[] | null;
  failed: boolean;
  filters: T;
  onChange: (filters: T) => void;
  // The names of the people that the user chose in this page visit, for the summary
  names: ReadonlyMap<string, string>;
  onNames: (people: FieldPerson[]) => void;
  send: Send;
  stale: () => boolean;
}

export const LIMIT_NOTE = `At most ${FIELD_FILTERS_MAX} custom field filters. Clear one to add another.`;
const ADDRESS_PERSON = "Person from the page address";

export function BoardFieldFilters<T extends FieldFilterPart>(props: BoardFieldFiltersProps<T>) {
  const { fields, failed, filters } = props;
  if (fields === null) {
    return failed ? <p role="alert">The custom field filters could not be loaded.</p> : null;
  }
  const offered = filterableFields(fields);
  if (offered.length === 0) {
    return null;
  }
  const used = new Set(filterKeys(filters));
  const full = used.size >= FIELD_FILTERS_MAX;
  return (
    <>
      {full && <p className="filter-note">{LIMIT_NOTE}</p>}
      {offered.map((field) => (
        <FieldFilter key={field.key} {...props} field={field} disabled={full && !used.has(field.key)} />
      ))}
    </>
  );
}

interface FieldFilterProps<T extends FieldFilterPart> extends BoardFieldFiltersProps<T> {
  field: FieldDefinition;
  disabled: boolean;
}

function FieldFilter<T extends FieldFilterPart>(props: FieldFilterProps<T>) {
  const { field, filters, onChange, disabled } = props;
  const values = filters.fieldValues?.[field.key] ?? [];
  const label = fieldLabel(field);
  const setValues = (next: string[]) => onChange(withValues(filters, field.key, next));
  if (RANGE_TYPES.has(field.type)) {
    const range = filters.fieldRanges?.[field.key];
    return (
      <RangeFilter
        field={field}
        label={label}
        range={range}
        disabled={disabled}
        onApply={(range) => onChange(withRange(filters, field.key, range))}
      />
    );
  }
  if (field.type === "checkbox") {
    return <CheckboxFilter label={label} values={values} disabled={disabled} onValues={setValues} />;
  }
  if (field.type === "person") {
    return <PersonFilter {...props} label={label} values={values} />;
  }
  return <OptionFilter field={field} label={label} values={values} disabled={disabled} onValues={setValues} />;
}

interface ValuesFilterProps {
  label: string;
  values: string[];
  disabled: boolean;
  onValues: (values: string[]) => void;
}

// A checkbox field: Any value, Yes or No.
function CheckboxFilter({ label, values, disabled, onValues }: ValuesFilterProps) {
  const value = values.length === 1 ? values[0] : "";
  return (
    <label>
      {label}{" "}
      <NativeSelect
        value={value}
        disabled={disabled}
        onChange={(event) => onValues(event.target.value === "" ? [] : [event.target.value])}
      >
        <option value="">Any value</option>
        <option value="true">Yes</option>
        <option value="false">No</option>
      </NativeSelect>
    </label>
  );
}

// A single-select or multi-select field: one checkbox for each option, in the option order.
function OptionFilter({ field, label, values, disabled, onValues }: ValuesFilterProps & { field: FieldDefinition }) {
  const choices = (field.settings.options ?? []).slice().sort((a, b) => a.order - b.order);
  const toggle = (id: string, on: boolean) =>
    onValues(on ? [...values, id] : values.filter((each) => each !== id));
  return (
    <fieldset className="filter-choices" disabled={disabled}>
      <legend>{label}</legend>
      {choices.length === 0 && <p>None.</p>}
      {choices.map((option) => (
        <label key={option.id}>
          <input
            type="checkbox"
            checked={values.includes(option.id)}
            onChange={(event) => toggle(option.id, event.target.checked)}
          />{" "}
          {option.label}
        </label>
      ))}
    </fieldset>
  );
}

interface RangeFilterProps {
  field: FieldDefinition;
  label: string;
  range: FieldRange | undefined;
  disabled: boolean;
  onApply: (range: FieldRange) => void;
}

// The bounds apply together, so a half-typed range sends no request.
// Round 2 (AT-31.1): the form stays mounted when a range applies, so the focus stays in it. When
// the applied range changes (an apply, Clear filters, a removal), the inputs show the applied
// range. A purge remounts every field control through the field round of the board.
function RangeFilter({ field, label, range, disabled, onApply }: RangeFilterProps) {
  const [from, setFrom] = useState(range?.from ?? "");
  const [to, setTo] = useState(range?.to ?? "");
  const applied = `${range?.from ?? ""}|${range?.to ?? ""}`;
  const [seen, setSeen] = useState(applied);
  if (seen !== applied) {
    setSeen(applied);
    setFrom(range?.from ?? "");
    setTo(range?.to ?? "");
  }
  const kind = field.type === "date" ? "date" : "number";
  const apply = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onApply({ from, to });
  };
  return (
    <form className="filter-text" aria-label={`${label} range`} onSubmit={apply}>
      <fieldset className="filter-choices" disabled={disabled}>
        <legend>{label}</legend>
        <label>
          From{" "}
          <Input type={kind} step={kind === "number" ? "any" : undefined} value={from} onChange={(event) => setFrom(event.target.value)} />
        </label>
        <label>
          To{" "}
          <Input type={kind} step={kind === "number" ? "any" : undefined} value={to} onChange={(event) => setTo(event.target.value)} />
        </label>
        {/* Not "Apply": the text filter owns that name on the filter bar. */}
        <Button type="submit" variant="outline">
          Set {label} range
        </Button>
      </fieldset>
    </form>
  );
}

function PersonFilter<T extends FieldFilterPart>(props: FieldFilterProps<T> & { label: string; values: string[] }) {
  const { field, label, values, filters, onChange, target, names, onNames, send, stale, disabled } = props;
  const chosen: FieldPerson[] = values.map((id) => ({ id, name: names.get(id) ?? ADDRESS_PERSON, active: true }));
  // A filter matches any chosen person (OR), so a single-person field takes several people too.
  const shape = { ...field, label, field_id: field.id, settings: { ...field.settings, cardinality: "multiple" } };
  return (
    <fieldset className="filter-choices filter-person">
      <legend>{label}</legend>
      <PersonPicker
        field={shape}
        idBase={`filter-${field.key}`}
        record={target.kind === "project" ? { projectId: target.id } : { operational: true }}
        chosen={chosen}
        onChange={(next) => {
          onNames(next);
          onChange(withValues(filters, field.key, next.map((person) => person.id)));
        }}
        disabled={disabled}
        send={send}
        stale={stale}
      />
    </fieldset>
  );
}
