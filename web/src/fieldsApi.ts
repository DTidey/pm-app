// Packet 099: the field definition routes of packets 084 and 086, for the field screens (spec 065
// section f). The server decides every access question. `send` is `adminRequest` on the admin
// screen and `requestJson` on the project board, so an admin answer 403 closes the admin screens
// only there.
import {
  type ApiResult,
  type Interaction,
  type RequestOptions,
  currentSession,
  inSession,
} from "./api";

export type FieldType =
  | "text"
  | "long_text"
  | "number"
  | "date"
  | "single_select"
  | "multi_select"
  | "person"
  | "checkbox"
  | "url";

export type FieldTier = "organisation" | "project";
// Packet 172 (CF-02): the record types of a field. A project custom field never targets `project`.
export type RecordType = "task" | "project" | "risk_issue";
export type FieldState = "active" | "retired";
export type Cardinality = "single" | "multiple";

// CSP-01: the palette names of the API (`OptionColour`). The UI sends a name, never CSS.
export const OPTION_COLOURS = [
  "grey",
  "red",
  "orange",
  "yellow",
  "green",
  "teal",
  "blue",
  "purple",
  "pink",
] as const;
export type OptionColour = (typeof OPTION_COLOURS)[number];

export interface FieldOption {
  id: string;
  label: string;
  colour: OptionColour;
  order: number;
}

export interface FieldSettings {
  options?: FieldOption[];
  decimal_places?: number;
  unit?: string | null;
  cardinality?: Cardinality;
}

// Packet 110 (CF-10): the latest change of a field that is active or failed. `error` is a safe
// reason code. The server never sends a label, a value or the requester.
export type FieldChangeState = "pending_dispatch" | "dispatched" | "running" | "done" | "failed";
export type FieldChangeError =
  | "denied"
  | "not_applicable"
  | "attempts_exhausted"
  | "job_cancelled"
  | "job_missing";

export interface FieldChange {
  id: string;
  kind: "convert" | "remove_option";
  state: FieldChangeState;
  error: FieldChangeError | null;
}

export interface FieldDefinition {
  id: string;
  key: string;
  tier: FieldTier;
  record_type: RecordType;
  project_id: string | null;
  label: string;
  help_text: string | null;
  type: FieldType;
  settings: FieldSettings;
  display_order: number;
  state: FieldState;
  revision: number;
  required_on_create: boolean;
  show_on_cards: boolean;
  contributors_only: boolean;
  show_in_summary: boolean;
  change?: FieldChange | null;
}

export interface FieldFlags {
  required_on_create?: boolean;
  show_on_cards?: boolean;
  contributors_only?: boolean;
  show_in_summary?: boolean;
}

// A new option has no ID. The server gives it one.
export interface OptionInput {
  id?: string;
  label: string;
  colour: OptionColour;
}

export interface SettingsInput {
  options?: OptionInput[];
  decimal_places?: number;
  unit?: string | null;
  cardinality?: Cardinality;
}

export interface FieldCreateBody extends FieldFlags {
  record_type: RecordType;
  project_id?: string;
  label: string;
  help_text?: string;
  type: FieldType;
  settings: SettingsInput;
}

export interface FieldEditBody extends FieldFlags {
  label?: string;
  help_text?: string | null;
  settings?: SettingsInput;
}

interface FieldListBody {
  items: FieldDefinition[];
  card_field_keys: string[] | null;
}

// The fields of one tier, active and retired, and the project card choices.
export interface FieldSet {
  active: FieldDefinition[];
  retired: FieldDefinition[];
  cardFieldKeys: string[];
}

export interface PromotionPreview {
  field: FieldDefinition;
  statement: string;
  active_organisation_fields: number;
  limit_reached: boolean;
}

export type Send = <T>(path: string, options: RequestOptions) => Promise<ApiResult<T>>;

const FIELDS_PATH = "/api/v1/fields";

function listPath(recordType: RecordType, state: FieldState, projectId: string | null): string {
  const project = projectId === null ? "" : `&project_id=${encodeURIComponent(projectId)}`;
  return `${FIELDS_PATH}?record_type=${recordType}${project}&state=${state}`;
}

// The active and the retired fields of one tier. Retired fields come only to the defining
// authority (01 section 6.2). Both reads belong to the session of the first (packet 051).
// Packet 172: of one record type.
export async function loadFieldSet(
  send: Send,
  tier: FieldTier,
  recordType: RecordType,
  projectId: string | null,
  interaction: Interaction,
): Promise<ApiResult<FieldSet>> {
  const session = currentSession();
  const read = (state: FieldState) =>
    inSession(session, () => send<FieldListBody>(listPath(recordType, state, projectId), { interaction }));
  const active = await read("active");
  if (active.kind !== "ok") {
    return active;
  }
  const retired = await read("retired");
  if (retired.kind !== "ok") {
    return retired;
  }
  const ofTier = (items: FieldDefinition[]) => items.filter((field) => field.tier === tier);
  return {
    kind: "ok",
    data: {
      active: ofTier(active.data.items),
      retired: ofTier(retired.data.items),
      cardFieldKeys: active.data.card_field_keys ?? [],
    },
  };
}

// Every write is a user action (SES-01 item 3) with the CSRF token of the session.
function write<T>(
  send: Send,
  path: string,
  csrfToken: string,
  extra: Partial<RequestOptions> = {},
): Promise<ApiResult<T>> {
  return send<T>(path, { interaction: "user", method: "POST", csrfToken, ...extra });
}

export function createField(send: Send, body: FieldCreateBody, csrfToken: string) {
  return write<FieldDefinition>(send, FIELDS_PATH, csrfToken, { body });
}

// CON-01: `If-Match` holds the revision that the form opened with.
export function editField(send: Send, field: FieldDefinition, body: FieldEditBody, csrfToken: string) {
  return write<FieldDefinition>(send, `${FIELDS_PATH}/${field.id}`, csrfToken, {
    method: "PATCH",
    body,
    ifMatch: field.revision,
  });
}

export function retireField(send: Send, fieldId: string, csrfToken: string) {
  return write<FieldDefinition>(send, `${FIELDS_PATH}/${fieldId}/retire`, csrfToken);
}

export function restoreField(send: Send, fieldId: string, csrfToken: string) {
  return write<FieldDefinition>(send, `${FIELDS_PATH}/${fieldId}/restore`, csrfToken);
}

export function readPromotion(send: Send, fieldId: string, interaction: Interaction) {
  return send<PromotionPreview>(`${FIELDS_PATH}/${fieldId}/promotion`, { interaction });
}

// Spec 065 section f: `If-Match` holds the field revision of the preview.
export function promoteField(send: Send, preview: PromotionPreview, csrfToken: string) {
  return write<FieldDefinition>(send, `${FIELDS_PATH}/${preview.field.id}/promote`, csrfToken, {
    ifMatch: preview.field.revision,
  });
}

// CF-06, AC-24 rule 2: the project custom fields on the project board cards, in this order.
export function setCardFields(send: Send, projectId: string, keys: string[], csrfToken: string) {
  return write<{ project_id: string; keys: string[] }>(
    send,
    `/api/v1/projects/${encodeURIComponent(projectId)}/card-fields`,
    csrfToken,
    { method: "PUT", body: { keys } },
  );
}
