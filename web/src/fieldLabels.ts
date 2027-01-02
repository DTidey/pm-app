// Packet 099: the screen names of the field types, palette colours and flags.
import type {
  FieldChange,
  FieldChangeError,
  FieldChangeState,
  FieldDefinition,
  FieldTier,
  FieldType,
  OptionColour,
  RecordType,
} from "./fieldsApi";

export const TYPE_LABELS: Record<FieldType, string> = {
  text: "Text",
  long_text: "Long text",
  number: "Number",
  date: "Date",
  single_select: "Single select",
  multi_select: "Multi select",
  person: "Person",
  checkbox: "Checkbox",
  url: "URL",
};

export const FIELD_TYPES = Object.keys(TYPE_LABELS) as FieldType[];

export const COLOUR_LABELS: Record<OptionColour, string> = {
  grey: "Grey",
  red: "Red",
  orange: "Orange",
  yellow: "Yellow",
  green: "Green",
  teal: "Teal",
  blue: "Blue",
  purple: "Purple",
  pink: "Pink",
};

// CF-11 (C) and DEC-52.13: the definition limits of packet 084 (`enums.py`).
export const FIELD_LIMITS: Record<FieldTier, number> = { organisation: 50, project: 30 };
export const OPTIONS_MAX = 100;
export const LABEL_MAX = 100;
export const OPTION_LABEL_MAX = 100;
export const UNIT_MAX = 20;
export const DECIMAL_PLACES_MAX = 6;

// Packet 172 (CF-02): the record type in a choice, and as a noun in a sentence.
export const RECORD_TYPE_LABELS: Record<RecordType, string> = {
  task: "Tasks",
  project: "Projects",
  risk_issue: "Risks and issues",
};
export const RECORD_NOUNS: Record<RecordType, string> = { task: "task", project: "project", risk_issue: "risk/issue" };

// CF-05 (DEC-52.11): only an organisation field on projects or risks/issues can be required when
// created. CF-06: only an organisation task field has "show on cards".
export function offersRequired(tier: FieldTier, recordType: RecordType): boolean {
  return tier === "organisation" && recordType !== "task";
}

export function offersCards(tier: FieldTier, recordType: RecordType): boolean {
  return tier === "organisation" && recordType === "task";
}

export function isSelect(type: FieldType): boolean {
  return type === "single_select" || type === "multi_select";
}

// The type with its setting, for the field list.
export function typeSummary(field: FieldDefinition): string {
  const name = TYPE_LABELS[field.type];
  if (field.type === "person") {
    return field.settings.cardinality === "multiple" ? `${name} (several people)` : `${name} (one person)`;
  }
  if (isSelect(field.type)) {
    const count = field.settings.options?.length ?? 0;
    return `${name} (${count} ${count === 1 ? "option" : "options"})`;
  }
  return name;
}

// The flags that are on. `showOnCards` is the card choice: the flag of an organisation field, or
// the project choice of a project field (CF-06).
export function flagNames(field: FieldDefinition, showOnCards: boolean): string[] {
  const names: string[] = [];
  if (field.required_on_create) {
    names.push("Required when created");
  }
  if (showOnCards) {
    names.push("Show on cards");
  }
  if (field.contributors_only) {
    names.push("Contributors only");
  }
  if (field.show_in_summary) {
    names.push("Show in summary");
  }
  return names;
}

// Packet 110 (spec 065 sections f and j): the state of a CF-10 change on the field list.
const CHANGE_ERRORS: Record<FieldChangeError, string> = {
  denied: "The requester can no longer change this field, or its project is archived.",
  not_applicable: "The field changed, so the change no longer applies.",
  attempts_exhausted: "The worker stopped 3 times.",
  job_cancelled: "The job was cancelled.",
  job_missing: "The job record is missing.",
};

// True while the server refuses other changes of the field (409 `field_change_pending`).
export function changeActive(field: FieldDefinition): boolean {
  return activeChangeText(field.change?.state) !== null;
}

// Packet 117: the words of an active change, the same on the field list and the task page. Null
// for no change, a done or failed change, and an unknown state.
export function activeChangeText(state: FieldChangeState | null | undefined): string | null {
  if (state === "running") {
    return "Applying the change";
  }
  if (state === "pending_dispatch" || state === "dispatched") {
    return "Waiting for the worker";
  }
  return null;
}

// The status text of a change, or null when there is nothing to show.
export function changeStatus(change: FieldChange | null | undefined): string | null {
  if (!change) {
    return null;
  }
  const active = activeChangeText(change.state);
  if (active !== null) {
    return active;
  }
  if (change.state === "failed") {
    const reason = change.error ? CHANGE_ERRORS[change.error] : "No reason was recorded.";
    return `The change failed. ${reason} No value changed.`;
  }
  return null;
}
