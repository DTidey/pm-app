// Packet 162 (AC6): the contract of each history entry, as the API sends it. The project history
// follows `api/src/pm/modules/projects/history.py` (`_entry`) and the entry schemas in
// `projects/schemas.py`. The history of a risk/issue follows `risks_issues/history.py` (`_entry`)
// and `risks_issues/schemas.py`. The field names come from `projects/edit.py` (`EDITABLE`) and
// `risks_issues/enums.py` (`TEXT_FIELDS`, `MANAGED_FIELDS`).
//
// Each check reads the value before any conversion and never throws. An entry that fails a check
// of its action gives null, and the list shows its fallback text.
import { LIFECYCLE_LABELS, RAG_LABELS, VISIBILITY_LABELS } from "./labels";
import { KIND_LABELS, RISK_STATUS_LABELS } from "./riskIssuesApi";
import { isValueChange } from "./valueHistory";

export type Entry = Record<string, unknown>;
type Check = (value: unknown) => boolean;

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function isObject(value: unknown): value is Entry {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function isKnown<T extends string>(labels: Record<T, string>, value: unknown): value is T {
  return typeof value === "string" && Object.hasOwn(labels, value);
}

const isString: Check = (value) => typeof value === "string";
const isUuid: Check = (value) => typeof value === "string" && UUID.test(value);
const isTimestamp: Check = (value) => typeof value === "string" && !Number.isNaN(Date.parse(value));
// The API blank rule: `_nonblank` in `api/src/pm/modules/projects/schemas.py` refuses a value
// whose Python `str.strip()` is empty. `strip()` removes the characters where `str.isspace()` is
// true, exactly these 29. JS `trim()` differs: it also removes U+FEFF, and it keeps U+001C-U+001F
// and U+0085. So the check uses this set, not `trim()`.
export const API_WHITESPACE =
  "\t\n\v\f\r\u001c\u001d\u001e\u001f \u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000";
const API_BLANK = new RegExp(`^[${API_WHITESPACE}]*$`);
const isNonBlank: Check = (value) => typeof value === "string" && !API_BLANK.test(value);
const known =
  (labels: Record<string, string>): Check =>
  (value) =>
    isKnown(labels, value);
const nullOr =
  (check: Check): Check =>
  (value) =>
    value === null || check(value);

// `NamedRef` and `UserRef`: an actor or a grantee. The name is empty for a profile without one.
export const isNamedRef: Check = (value) => isObject(value) && isUuid(value.id) && isString(value.name);

// `ResponsiblePerson`: the ID, the current name and `active`.
export const isPerson: Check = (value) =>
  isObject(value) && isUuid(value.id) && isString(value.name) && typeof value.active === "boolean";

// A list of field names: not empty, each a known name, none twice.
function fieldList(allowed: readonly string[]): Check {
  return (value) =>
    Array.isArray(value) &&
    value.length > 0 &&
    new Set(value).size === value.length &&
    value.every((name) => typeof name === "string" && allowed.includes(name));
}

const PROJECT_FIELDS = ["name", "description", "start_date", "target_date", "priority", "lifecycle_status"] as const;
const STATUS_FIELD = "lifecycle_status";
const TEXT_FIELDS = ["title", "description", "action_notes"] as const;
const MANAGED_FIELDS = ["kind", "status", "responsible_person_id"] as const;

// The keys of every entry (`_HistoryEntry`).
const BASE: Record<string, Check> = { id: isUuid, occurred_at: isTimestamp, actor: isNamedRef };

interface Contract {
  keys: Record<string, Check>;
  // A rule between keys, for example the field names against the changes.
  rule?: (entry: Entry) => boolean;
}

const fields = (entry: Entry): string[] => entry.fields as string[];

// The packet 158 grant entry: the grantee type and the grantee with its current name.
const GRANT: Contract = { keys: { grantee_type: known({ user: "", team: "" }), grantee: isNamedRef } };

export const PROJECT_CONTRACTS: Record<string, Contract> = {
  "project.edited": {
    keys: { fields: fieldList(PROJECT_FIELDS) },
    rule: (entry) => !fields(entry).includes(STATUS_FIELD),
  },
  "project.lifecycle_changed": {
    keys: { fields: fieldList(PROJECT_FIELDS), from_status: known(LIFECYCLE_LABELS), to_status: known(LIFECYCLE_LABELS) },
    rule: (entry) => fields(entry).includes(STATUS_FIELD),
  },
  "project.rag_changed": { keys: { rating: known(RAG_LABELS), reason: isNonBlank } },
  "project.grant_added": GRANT,
  "project.grant_removed": GRANT,
  "project.visibility_changed": { keys: { from_visibility: known(VISIBILITY_LABELS), to_visibility: known(VISIBILITY_LABELS) } },
  // Packet 165 (`OwnerChangedEntry`, `_entry` in `projects/history.py`): the former and the new
  // owner, each with its current name.
  "project.owner_changed": { keys: { from_owner: isNamedRef, to_owner: isNamedRef } },
  // Packet 166 (`ArchiveChangedEntry`, `ARCHIVE_ACTIONS` in `projects/history.py`): the keys of
  // every entry only.
  "project.archived": { keys: {} },
  "project.restored": { keys: {} },
  // Packet 168 (CF-12, `CustomValuesChangedEntry`): one changed custom value (`valueHistory.ts`).
  "project.custom_values_changed": { keys: { change: isValueChange } },
};

// A managed edit names exactly the fields of its changes (`_change` in `risks_issues/history.py`):
// a change is an object when its field is named and null otherwise.
const CHANGE_KEYS = { kind: "kind", status: "status", responsible_person: "responsible_person_id" } as const;

function changesMatchFields(entry: Entry): boolean {
  return Object.entries(CHANGE_KEYS).every(([key, field]) => (entry[key] !== null) === fields(entry).includes(field));
}

export const RISK_CONTRACTS: Record<string, Contract> = {
  "risk_issue.created": {
    keys: { kind: known(KIND_LABELS), status: known(RISK_STATUS_LABELS), responsible_person: nullOr(isPerson) },
  },
  "risk_issue.edited": {
    keys: {
      fields: fieldList(MANAGED_FIELDS),
      kind: nullOr(isObject),
      status: nullOr(isObject),
      responsible_person: nullOr(isObject),
    },
    rule: changesMatchFields,
  },
  "risk_issue.corrected": { keys: { fields: fieldList(TEXT_FIELDS) } },
  "risk_issue.withdrawn": { keys: {} },
  "risk_issue.restored": { keys: {} },
  // Packet 168 (CF-12, `CustomValuesChangedEntry`): one changed custom value (`valueHistory.ts`).
  "risk_issue.custom_values_changed": { keys: { change: isValueChange } },
};

// The entry when it meets the contract of its action, or null. A key must be present, so a
// missing key fails also where null is allowed.
export function checked(contracts: Record<string, Contract>, value: unknown): Entry | null {
  if (!isObject(value) || typeof value.action !== "string" || !Object.hasOwn(contracts, value.action)) {
    return null;
  }
  const contract = contracts[value.action];
  const keys = { ...BASE, ...contract.keys };
  const valid = Object.entries(keys).every(([key, check]) => Object.hasOwn(value, key) && check(value[key]));
  return valid && (contract.rule?.(value) ?? true) ? value : null;
}

// The list key of an entry: its ID when it is a string, otherwise its place in the list.
export function listKey(value: unknown, index: number): string {
  return isObject(value) && typeof value.id === "string" ? value.id : `entry-${index}`;
}
