// Packet 099: the state of the field form and the request bodies that it sends (packet 084).
import { isSelect, offersCards, offersRequired } from "./fieldLabels";
import type {
  Cardinality,
  FieldCreateBody,
  FieldDefinition,
  FieldEditBody,
  FieldTier,
  FieldType,
  OptionColour,
  RecordType,
  SettingsInput,
} from "./fieldsApi";

// `key` is the React key of a row. A saved option keeps its `id` (CF-10: never removed here).
export interface OptionDraft {
  key: number;
  id?: string;
  label: string;
  colour: OptionColour;
}

export interface FieldDraft {
  label: string;
  helpText: string;
  type: FieldType;
  options: OptionDraft[];
  decimalPlaces: number;
  unit: string;
  cardinality: Cardinality;
  requiredOnCreate: boolean;
  showOnCards: boolean;
  contributorsOnly: boolean;
  showInSummary: boolean;
}

let nextKey = 0;

export function optionKey(): number {
  nextKey += 1;
  return nextKey;
}

export function draftOf(field: FieldDefinition | undefined): FieldDraft {
  const settings = field?.settings ?? {};
  return {
    label: field?.label ?? "",
    helpText: field?.help_text ?? "",
    type: field?.type ?? "text",
    options: (settings.options ?? []).map((option) => ({ ...option, key: optionKey() })),
    decimalPlaces: settings.decimal_places ?? 0,
    unit: settings.unit ?? "",
    cardinality: settings.cardinality ?? "single",
    requiredOnCreate: field?.required_on_create ?? false,
    showOnCards: field?.show_on_cards ?? false,
    contributorsOnly: field?.contributors_only ?? false,
    showInSummary: field?.show_in_summary ?? false,
  };
}

// The settings of the type (`registry.SETTINGS`). An empty unit is no unit.
export function settingsOf(draft: FieldDraft): SettingsInput {
  if (isSelect(draft.type)) {
    return {
      options: draft.options.map(({ id, label, colour }) => (id === undefined ? { label, colour } : { id, label, colour })),
    };
  }
  if (draft.type === "number") {
    return { decimal_places: draft.decimalPlaces, unit: draft.unit === "" ? null : draft.unit };
  }
  return draft.type === "person" ? { cardinality: draft.cardinality } : {};
}

// CF-06: only organisation task fields have "show on cards". The project chooses its card fields.
// CF-05: only organisation project and risk/issue fields are required when created (packet 172).
export function createBody(
  draft: FieldDraft,
  tier: FieldTier,
  recordType: RecordType,
  projectId: string | null,
): FieldCreateBody {
  return {
    record_type: recordType,
    ...(projectId === null ? {} : { project_id: projectId }),
    label: draft.label,
    ...(draft.helpText === "" ? {} : { help_text: draft.helpText }),
    type: draft.type,
    settings: settingsOf(draft),
    ...(offersRequired(tier, recordType) ? { required_on_create: draft.requiredOnCreate } : {}),
    ...(offersCards(tier, recordType) ? { show_on_cards: draft.showOnCards } : {}),
    contributors_only: draft.contributorsOnly,
    show_in_summary: draft.showInSummary,
  };
}

function settingsChanged(field: FieldDefinition, draft: FieldDraft): boolean {
  if (isSelect(field.type)) {
    const before = (field.settings.options ?? []).map(({ id, label, colour }) => ({ id, label, colour }));
    return JSON.stringify(before) !== JSON.stringify(settingsOf(draft).options);
  }
  if (field.type === "number") {
    const unit = draft.unit === "" ? null : draft.unit;
    return field.settings.decimal_places !== draft.decimalPlaces || (field.settings.unit ?? null) !== unit;
  }
  return false; // CF-10: the person cardinality changes only through a conversion (I3-19)
}

// Only the changed attributes, so an unchanged "Contributors only" does not take the disclosure
// lock (AC-25 rule 20). An empty help text clears it.
export function editBody(field: FieldDefinition, draft: FieldDraft): FieldEditBody {
  const body: FieldEditBody = {};
  if (draft.label !== field.label) {
    body.label = draft.label;
  }
  if (draft.helpText !== (field.help_text ?? "")) {
    body.help_text = draft.helpText === "" ? null : draft.helpText;
  }
  if (settingsChanged(field, draft)) {
    body.settings = settingsOf(draft);
  }
  if (offersRequired(field.tier, field.record_type) && draft.requiredOnCreate !== field.required_on_create) {
    body.required_on_create = draft.requiredOnCreate;
  }
  if (offersCards(field.tier, field.record_type) && draft.showOnCards !== field.show_on_cards) {
    body.show_on_cards = draft.showOnCards;
  }
  if (draft.contributorsOnly !== field.contributors_only) {
    body.contributors_only = draft.contributorsOnly;
  }
  if (draft.showInSummary !== field.show_in_summary) {
    body.show_in_summary = draft.showInSummary;
  }
  return body;
}
