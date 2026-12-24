// Packet 099: the field definitions of the field screen tests (packet 084 `FieldView`).
import type { FieldDefinition } from "./fieldsApi";
import { PROJECT_ID, json } from "./testSupport";

let counter = 0;

export function fieldOf(extra: Partial<FieldDefinition> = {}): FieldDefinition {
  counter += 1;
  const n = String(counter).padStart(4, "0");
  return {
    id: `0190f000-0000-7000-8000-00000000${n}`,
    key: `f_${n.replace(/0/g, "a")}xy`,
    tier: "organisation",
    record_type: "task",
    project_id: null,
    label: `Field ${counter}`,
    help_text: null,
    type: "text",
    settings: {},
    display_order: counter,
    state: "active",
    revision: 1,
    required_on_create: false,
    show_on_cards: false,
    contributors_only: false,
    show_in_summary: false,
    ...extra,
  };
}

export function projectFieldOf(extra: Partial<FieldDefinition> = {}): FieldDefinition {
  return fieldOf({ tier: "project", project_id: PROJECT_ID, ...extra });
}

export const ORG_ACTIVE = "GET /api/v1/fields?record_type=task&state=active";
export const ORG_RETIRED = "GET /api/v1/fields?record_type=task&state=retired";
export const PROJECT_ACTIVE = `GET /api/v1/fields?record_type=task&project_id=${PROJECT_ID}&state=active`;
export const PROJECT_RETIRED = `GET /api/v1/fields?record_type=task&project_id=${PROJECT_ID}&state=retired`;
export const CREATE = "POST /api/v1/fields";
export const CARD_FIELDS = `PUT /api/v1/projects/${PROJECT_ID}/card-fields`;

export function fieldList(items: FieldDefinition[], cardFieldKeys: string[] | null = null) {
  return () => json({ items, card_field_keys: cardFieldKeys });
}

export function problem(type: string, status: number) {
  return () => json({ type, title: type, status }, status);
}

export function fieldPath(field: FieldDefinition, action = ""): string {
  return `/api/v1/fields/${field.id}${action}`;
}
