// Packet 109 (I3-17, CF-13, CF-15, KX-03, KX-11): the custom field filters and Sort by of both
// boards, on the API of packet 097.
//
// - Filterable types: single-select, multi-select, person, checkbox, date range and number range.
//   Sortable types: text, URL, number, date, checkbox, single-select and person (spec 065 f).
// - A team board offers active organisation task fields only. A project board also offers its
//   project custom fields (KX-11, CF-13, AC-24 rule 7). A retired field is never offered.
// - C (DEC-29.5, AC-29 rule 10): the page address holds `cf.<key>` with option IDs, user IDs or
//   `true`/`false` only. Date and number ranges stay in page memory, as the text filter does.
// - Options of one field combine with OR, different fields with AND (KX-03). At most 10 custom
//   field filters for each request (Decision 13).
import type { FieldDefinition, FieldType } from "./fieldsApi";
import {
  type BoardOrder,
  FIELD_KEY,
  FIELD_PREFIX,
  MANUAL_ORDER,
  parseOrder,
  sortFieldKey,
} from "./boardSort";

export const FIELD_FILTERS_MAX = 10; // Decision 13 (spec 065)
const FIELD_VALUES_MAX = 100; // the server bound on the values of one key (packet 097)
const VALUE_TEXT_MAX = 40; // the server bound on one value or bound (`RANGE_TEXT_MAX`)

export const FILTERABLE: ReadonlySet<FieldType> = new Set<FieldType>([
  "single_select",
  "multi_select",
  "person",
  "checkbox",
  "date",
  "number",
]);
export const SORTABLE: ReadonlySet<FieldType> = new Set<FieldType>([
  "text",
  "url",
  "number",
  "date",
  "checkbox",
  "single_select",
  "person",
]);
export const RANGE_TYPES: ReadonlySet<FieldType> = new Set<FieldType>(["date", "number"]);

// One inclusive range. An empty bound is open.
export interface FieldRange {
  from: string;
  to: string;
}

export type FieldValues = Record<string, string[]>;
export type FieldRanges = Record<string, FieldRange>;

// The custom field part of the board filters. Absent parts are empty.
export interface FieldFilterPart {
  fieldValues?: FieldValues;
  fieldRanges?: FieldRanges;
}

// The fields that a board offers: active task fields of the right tier for the board kind.
export function boardFields(fields: FieldDefinition[], board: "project" | "team"): FieldDefinition[] {
  return fields.filter(
    (field) =>
      field.state === "active" &&
      field.record_type === "task" &&
      (board === "project" || field.tier === "organisation"),
  );
}

export function filterableFields(fields: FieldDefinition[]): FieldDefinition[] {
  return fields.filter((field) => FILTERABLE.has(field.type));
}

export function sortableFields(fields: FieldDefinition[]): FieldDefinition[] {
  return fields.filter((field) => SORTABLE.has(field.type));
}

function cleanValues(values: string[]): string[] {
  const kept = values.filter((value) => value !== "" && value.length <= VALUE_TEXT_MAX);
  return [...new Set(kept)].sort().slice(0, FIELD_VALUES_MAX);
}

// The `cf.<key>` values of a page address, sorted by key. A name that is not `cf.<key>` with a
// key of the key form is not read, and a range bound in an address is never read (DEC-29.5).
export function parseFieldValues(params: URLSearchParams): FieldValues {
  const keys = new Set<string>();
  for (const name of params.keys()) {
    const key = name.startsWith(FIELD_PREFIX) ? name.slice(FIELD_PREFIX.length) : "";
    if (FIELD_KEY.test(key)) {
      keys.add(key);
    }
  }
  const found: FieldValues = {};
  for (const key of [...keys].sort().slice(0, FIELD_FILTERS_MAX)) {
    const values = cleanValues(params.getAll(`${FIELD_PREFIX}${key}`));
    if (values.length > 0) {
      found[key] = values;
    }
  }
  return found;
}

// True when the address holds a `cf.` name that the board does not read, so the board says that
// it removed it.
export function hasUnreadFieldParams(search: string): boolean {
  const params = new URLSearchParams(search);
  const read = parseFieldValues(params);
  return [...params.keys()].some((name) => {
    if (!name.startsWith(FIELD_PREFIX)) {
      return false;
    }
    const values = read[name.slice(FIELD_PREFIX.length)];
    return values === undefined || new Set(params.getAll(name)).size !== values.length;
  });
}

// Round 2: true when the address holds a `cf.` sort that the board does not read, that is a key
// outside the key form or a bad direction. The board then shows the manual order with a notice.
export function hasUnreadFieldSort(search: string): boolean {
  const params = new URLSearchParams(search);
  const sort = params.get("sort");
  return sort !== null && sort.startsWith(FIELD_PREFIX) && sortFieldKey(parseOrder(search)) === null;
}

function sortedEntries<T>(record: Record<string, T> | undefined): [string, T][] {
  return Object.entries(record ?? {}).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
}

export function hasRange(range: FieldRange | undefined): range is FieldRange {
  return range !== undefined && (range.from !== "" || range.to !== "");
}

// The address part: `cf.<key>` values only, in key order.
export function appendFieldValues(params: URLSearchParams, part: FieldFilterPart): void {
  for (const [key, values] of sortedEntries(part.fieldValues)) {
    for (const value of values) {
      params.append(`${FIELD_PREFIX}${key}`, value);
    }
  }
}

// The API part adds the range bounds, in key order.
export function appendFieldRanges(params: URLSearchParams, part: FieldFilterPart): void {
  for (const [key, range] of sortedEntries(part.fieldRanges)) {
    if (range.from !== "") {
      params.set(`${FIELD_PREFIX}${key}.from`, range.from);
    }
    if (range.to !== "") {
      params.set(`${FIELD_PREFIX}${key}.to`, range.to);
    }
  }
}

// The keys of every custom field filter that is set.
export function filterKeys(part: FieldFilterPart): string[] {
  const keys = new Set(Object.keys(part.fieldValues ?? {}));
  for (const [key, range] of Object.entries(part.fieldRanges ?? {})) {
    if (hasRange(range)) {
      keys.add(key);
    }
  }
  return [...keys].sort();
}

// The part with new values for one key. No values remove the key.
export function withValues<T extends FieldFilterPart>(part: T, key: string, values: string[]): T {
  const next = { ...part.fieldValues };
  const clean = cleanValues(values);
  if (clean.length === 0) {
    delete next[key];
  } else {
    next[key] = clean;
  }
  return { ...part, fieldValues: next };
}

// The part with a new range for one key. An empty range removes the key.
export function withRange<T extends FieldFilterPart>(part: T, key: string, range: FieldRange): T {
  const next = { ...part.fieldRanges };
  const clean = { from: range.from.trim(), to: range.to.trim() };
  if (hasRange(clean)) {
    next[key] = clean;
  } else {
    delete next[key];
  }
  return { ...part, fieldRanges: next };
}

// The part without the filters of these keys (AC-29 rule 3, ARCHITECTURE.md 5.3).
export function withoutKeys<T extends FieldFilterPart>(part: T, keys: Iterable<string>): T {
  const gone = new Set(keys);
  const keep = <V>(record: Record<string, V> | undefined) =>
    Object.fromEntries(Object.entries(record ?? {}).filter(([key]) => !gone.has(key)));
  return { ...part, fieldValues: keep(part.fieldValues), fieldRanges: keep(part.fieldRanges) };
}

// The option IDs of a select field.
function optionIds(field: FieldDefinition): Set<string> {
  return new Set((field.settings.options ?? []).map((option) => option.id));
}

// The keys whose filter the offered fields no longer allow: an absent field, a type that is not
// filterable, a range on a type without ranges, or values on a range type.
export function unavailableFilterKeys(part: FieldFilterPart, offered: FieldDefinition[]): string[] {
  const byKey = new Map(filterableFields(offered).map((field) => [field.key, field]));
  const gone = new Set<string>();
  for (const key of Object.keys(part.fieldValues ?? {})) {
    const field = byKey.get(key);
    if (field === undefined || RANGE_TYPES.has(field.type)) {
      gone.add(key);
    }
  }
  for (const [key, range] of Object.entries(part.fieldRanges ?? {})) {
    const field = byKey.get(key);
    if (hasRange(range) && (field === undefined || !RANGE_TYPES.has(field.type))) {
      gone.add(key);
    }
  }
  return [...gone].sort();
}

// The selected options that a select field no longer has. The API refuses them with
// `invalid_reference`, which names no key, so the board finds them here.
export function staleOptions(part: FieldFilterPart, offered: FieldDefinition[]): FieldValues {
  const stale: FieldValues = {};
  for (const field of offered) {
    if (field.type !== "single_select" && field.type !== "multi_select") {
      continue;
    }
    const ids = optionIds(field);
    const values = (part.fieldValues?.[field.key] ?? []).filter((value) => !ids.has(value));
    if (values.length > 0) {
      stale[field.key] = values;
    }
  }
  return stale;
}

// The part without these values of their keys.
export function withoutValues<T extends FieldFilterPart>(part: T, stale: FieldValues): T {
  let next = part;
  for (const [key, values] of Object.entries(stale)) {
    const kept = (part.fieldValues?.[key] ?? []).filter((value) => !values.includes(value));
    next = withValues(next, key, kept);
  }
  return next;
}

// The order without a sort by an unavailable field: the manual order (ARCHITECTURE.md 5.3).
export function availableOrder(order: BoardOrder, offered: FieldDefinition[]): BoardOrder {
  const key = sortFieldKey(order);
  if (key === null) {
    return order;
  }
  return sortableFields(offered).some((field) => field.key === key) ? order : MANUAL_ORDER;
}

const CHECKBOX_SUMMARY: Record<string, string> = { true: "Yes", false: "No" };

function valueText(field: FieldDefinition, values: string[], names: ReadonlyMap<string, string>): string {
  if (field.type === "checkbox") {
    return values.map((value) => CHECKBOX_SUMMARY[value] ?? value).join(" or ");
  }
  if (field.type === "person") {
    const known = values.map((id) => names.get(id));
    if (known.every((name) => name !== undefined)) {
      return known.join(" or ");
    }
    return `${values.length} ${values.length === 1 ? "person" : "people"}`;
  }
  const labels = new Map((field.settings.options ?? []).map((option) => [option.id, option.label]));
  return values.map((id) => labels.get(id) ?? "a removed option").join(" or ");
}

function rangeText(range: FieldRange): string {
  if (range.from !== "" && range.to !== "") {
    return `from ${range.from} to ${range.to}`;
  }
  return range.from !== "" ? `from ${range.from}` : `up to ${range.to}`;
}

// KX-01: the summary parts of the custom field filters. Labels come from the offered fields. Until
// they load, or after a purge, the summary counts the filters and names no field (AC-29 rule 3).
export function fieldSummary(
  part: FieldFilterPart,
  offered: FieldDefinition[] | null,
  names: ReadonlyMap<string, string>,
): string[] {
  const keys = filterKeys(part);
  if (keys.length === 0) {
    return [];
  }
  if (offered === null) {
    return [`${keys.length} custom field ${keys.length === 1 ? "filter" : "filters"}`];
  }
  const byKey = new Map(offered.map((field) => [field.key, field]));
  return keys.map((key) => {
    const field = byKey.get(key);
    if (field === undefined) {
      return "a custom field that is not available";
    }
    const range = part.fieldRanges?.[key];
    if (hasRange(range)) {
      return `${field.label} ${rangeText(range)}`;
    }
    return `${field.label} is ${valueText(field, part.fieldValues?.[key] ?? [], names)}`;
  });
}

// The page memory form of the ranges (DEC-29.5): JSON in the text memory of the app shell, so
// sign-out and an account switch drop it with the text. Empty when no range is set.
export function rangesMemory(part: FieldFilterPart): string {
  const set = Object.entries(part.fieldRanges ?? {}).filter(([, range]) => hasRange(range));
  return set.length === 0 ? "" : JSON.stringify(Object.fromEntries(set));
}

// The ranges of a memory entry. A malformed entry or bound gives no range.
export function rangesFromMemory(text: string | undefined): FieldRanges {
  if (text === undefined || text === "") {
    return {};
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch {
    return {};
  }
  if (typeof parsed !== "object" || parsed === null) {
    return {};
  }
  const ranges: FieldRanges = {};
  for (const [key, value] of Object.entries(parsed as Record<string, unknown>)) {
    const { from, to } = (value ?? {}) as { from?: unknown; to?: unknown };
    const range = { from: typeof from === "string" ? from : "", to: typeof to === "string" ? to : "" };
    if (FIELD_KEY.test(key) && range.from.length <= VALUE_TEXT_MAX && range.to.length <= VALUE_TEXT_MAX && hasRange(range)) {
      ranges[key] = range;
    }
  }
  return ranges;
}
