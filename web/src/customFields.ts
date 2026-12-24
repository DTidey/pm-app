// Packet 100 (I3-15, spec 065 section f): the custom field values of the task page, the create
// form and the board cards. One module turns a stored value into display text and into the draft
// of an editor, and a draft back into the value that `custom_values` sends.
//
// C (CF-11): values are plain text. Every caller renders the text as a React text node, never as
// HTML. C (CF-08): a stored inactive person shows as inactive.
import type { FieldOption, FieldType } from "./fieldsApi";
import type { FieldPerson } from "./taskApi";

// The part of a field definition that display and editing need. A task field (packet 086), a
// card field (packet 102) and a definition of the field list (packet 084) all have it.
export interface FieldShape {
  key: string;
  label: string;
  type: string;
  settings: Record<string, unknown>;
}

// The editor state of one field. Text types keep the typed text, so the user never loses it.
export type Draft = string | string[] | boolean | FieldPerson[];

export const EMPTY_TEXT = "Not set";
export const INACTIVE = "(inactive)";
export const REMOVED_OPTION = "(removed option)";
export const PEOPLE_MAX = 20; // C (CF-16)

const TEXT_TYPES = new Set(["text", "long_text", "url", "number", "date"]);

export function options(field: FieldShape): FieldOption[] {
  const found = field.settings.options;
  if (!Array.isArray(found)) {
    return [];
  }
  return (found as FieldOption[]).slice().sort((a, b) => a.order - b.order);
}

export function cardinality(field: FieldShape): "single" | "multiple" {
  return field.settings.cardinality === "single" ? "single" : "multiple";
}

function optionLabel(field: FieldShape, id: unknown): string {
  return options(field).find((option) => option.id === id)?.label ?? REMOVED_OPTION;
}

export function personLabel(person: FieldPerson): string {
  const name = person.name === "" ? "Unnamed user" : person.name;
  return person.active ? name : `${name} ${INACTIVE}`;
}

function numberText(field: FieldShape, value: number): string {
  const unit = field.settings.unit;
  return typeof unit === "string" && unit !== "" ? `${value} ${unit}` : String(value);
}

// The display text of a stored value. Null for an empty value. `people` holds the stored people
// of a person field with the current names (packet 094).
export function displayValue(field: FieldShape, value: unknown, people?: FieldPerson[] | null): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  switch (field.type) {
    case "checkbox":
      return value === true ? "Yes" : "No";
    case "number":
      return typeof value === "number" ? numberText(field, value) : String(value);
    case "single_select":
      return optionLabel(field, value);
    case "multi_select":
      return Array.isArray(value) ? value.map((id) => optionLabel(field, id)).join(", ") : null;
    case "person":
      return people === undefined || people === null || people.length === 0
        ? null
        : people.map(personLabel).join(", ");
    default:
      return typeof value === "string" ? value : String(value);
  }
}

// The draft of an editor for a stored value.
export function draftOf(field: FieldShape, value: unknown, people?: FieldPerson[] | null): Draft {
  switch (field.type) {
    case "checkbox":
      return value === true;
    case "multi_select":
      return Array.isArray(value) ? value.filter((id): id is string => typeof id === "string") : [];
    case "person":
      return people ?? [];
    case "number":
      // Round 3: a stored value of another form shows as text, so the editor never hides it
      return typeof value === "number" || typeof value === "string" ? String(value) : "";
    default:
      return typeof value === "string" ? value : "";
  }
}

// The value that `custom_values` sends for a draft. Null clears the key. A number that does not
// parse goes as typed, so the server refuses it with the field named (no silent change, 01
// section 12.1).
export function valueOf(field: FieldShape, draft: Draft): unknown {
  if (field.type === "checkbox") {
    return draft === true;
  }
  if (Array.isArray(draft)) {
    if (draft.length === 0) {
      return null;
    }
    return draft.map((item) => (typeof item === "string" ? item : item.id));
  }
  if (typeof draft !== "string" || draft === "") {
    return null;
  }
  if (field.type === "number") {
    return numberOf(draft);
  }
  return draft;
}

// A plain decimal, with an optional exponent. Not hex, binary or octal, and no spaces.
const DECIMAL = /^-?\d+(\.\d+)?([eE][+-]?\d+)?$/;
// A double holds every decimal of 15 significant digits exactly.
const EXACT_DIGITS = 15;

// The significant digits of a decimal text, without the sign, the point, the exponent, and the
// leading and trailing zeros.
function significantDigits(text: string): number {
  const [mantissa] = text.replace(/^-/, "").split(/[eE]/);
  return mantissa.replace(".", "").replace(/^0+/, "").replace(/0+$/, "").length;
}

// 01 section 12.1: no typed number changes silently. Only a plain decimal that a double holds
// exactly becomes a number. Any other text goes as typed, so the server refuses it and names
// the field.
export function numberOf(draft: string): number | string {
  if (!DECIMAL.test(draft) || significantDigits(draft) > EXACT_DIGITS) {
    return draft;
  }
  const parsed = Number(draft);
  return Number.isFinite(parsed) ? parsed : draft;
}

// True when the draft holds a value. The create form sends only these.
export function filled(field: FieldShape, draft: Draft | undefined): boolean {
  if (draft === undefined) {
    return false;
  }
  if (field.type === "checkbox") {
    return draft === true;
  }
  return valueOf(field, draft) !== null;
}

export function isTextType(type: string): boolean {
  return TEXT_TYPES.has(type);
}

// What a valid value of the type is (CF-11, CF-16). The refusal next to an editor names it.
export function valueRule(field: FieldShape): string {
  switch (field.type as FieldType) {
    case "text":
      return "Enter at most 500 characters.";
    case "long_text":
      return "Enter at most 10,000 characters.";
    case "url":
      return "Enter an http or https address of at most 2,000 characters.";
    case "number":
      return "Enter a number between minus and plus 10^15 with at most 6 decimal places.";
    case "date":
      return "Enter a valid date.";
    case "single_select":
      return "Choose one available option.";
    case "multi_select":
      return "Choose available options, each one once.";
    case "person":
      return cardinality(field) === "single"
        ? "Choose one active person."
        : `Choose at most ${PEOPLE_MAX} active people, each one once.`;
    default:
      return "Choose Yes or No.";
  }
}
