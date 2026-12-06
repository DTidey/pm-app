// Packet 013: the 422 `detail` items of a create, sorted to the form fields that show them.
import type { ValidationItem } from "./api";

export const FORM_LEVEL = "_form";

export type FieldErrors = Record<string, string[]>;

// Pydantic writes "Value error, " before the message of a custom validator.
function cleanMessage(msg: string): string {
  return msg.replace(/^Value error, /, "");
}

// `loc` ["body", "<field>"] belongs to a known field. Every other item is a form-level message.
export function fieldErrors(items: ValidationItem[], fields: readonly string[]): FieldErrors {
  const errors: FieldErrors = {};
  for (const item of items) {
    const field = item.loc.length === 2 && item.loc[0] === "body" ? String(item.loc[1]) : "";
    const key = fields.includes(field) ? field : FORM_LEVEL;
    (errors[key] ??= []).push(cleanMessage(String(item.msg)));
  }
  return errors;
}
