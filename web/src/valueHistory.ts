// Packet 168 (CF-12, AT-60): the custom value entries of the project history and the risk/issue
// history. The API (`CustomValueChange` in `api/src/pm/modules/fields/schemas.py`, built by
// `history_changes()` in `fields/record_values.py`) sends one changed field in `change`: the field
// ID, key, current label and type, `edited`, the stored `before` and `after` values and `labels`,
// the current label of each option ID and the name of each person ID that the values name.
//
// Long text (`edited: true`) has no values: the entry says that the field was edited. The check
// never throws, and an entry that fails it shows the fallback text of its list.
import { EMPTY_TEXT, REMOVED_OPTION } from "./customFields";
import type { Entry } from "./historyContract";

// A local copy of `isObject()` of `historyContract.ts`, which imports this file.
function isObject(value: unknown): value is Entry {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const SELECT_TYPES = new Set(["single_select", "multi_select"]);

function isLabels(value: unknown): boolean {
  return isObject(value) && Object.values(value).every((label) => typeof label === "string");
}

// A stored value: null, a text, a finite number, a flag or a list of texts.
function isStored(value: unknown): boolean {
  if (value === null || typeof value === "string" || typeof value === "boolean") {
    return true;
  }
  if (typeof value === "number") {
    return Number.isFinite(value);
  }
  return Array.isArray(value) && value.every((part) => typeof part === "string");
}

export function isValueChange(value: unknown): boolean {
  if (!isObject(value)) {
    return false;
  }
  const keys = ["field_id", "key", "label", "type", "edited", "before", "after", "labels"];
  return (
    keys.every((key) => Object.hasOwn(value, key)) &&
    typeof value.field_id === "string" &&
    UUID.test(value.field_id) &&
    typeof value.key === "string" &&
    typeof value.label === "string" &&
    typeof value.type === "string" &&
    typeof value.edited === "boolean" &&
    isStored(value.before) &&
    isStored(value.after) &&
    isLabels(value.labels)
  );
}

// One stored value as text. Options and people show their current label or name.
function shown(value: unknown, type: string, labels: Record<string, string>): string {
  if (value === null) {
    return EMPTY_TEXT;
  }
  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }
  const named = (id: string) => labels[id] ?? (SELECT_TYPES.has(type) ? REMOVED_OPTION : "a user");
  if (Array.isArray(value)) {
    return value.map((part) => named(part as string)).join(", ");
  }
  if (typeof value === "string" && (SELECT_TYPES.has(type) || type === "person")) {
    return named(value);
  }
  return String(value);
}

// The text of a valid entry, for example "changed Stage from Low to High.".
export function valueChangeText(entry: Entry): string {
  const change = entry.change as Entry;
  const label = (change.label as string).trim() || "a field";
  if (change.edited) {
    return `edited ${label}.`;
  }
  const labels = change.labels as Record<string, string>;
  const type = change.type as string;
  return `changed ${label} from ${shown(change.before, type, labels)} to ${shown(change.after, type, labels)}.`;
}
