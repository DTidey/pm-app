// Packet 099: the message of each refused field write (spec 065 section f, CF-11, AT-59). The
// server checks every value. The screen never cuts a value to fit a limit (01 section 12.1): it
// explains the refusal next to the control.
import type { ApiResult } from "./api";
import { FIELD_LIMITS, OPTIONS_MAX, OPTION_LABEL_MAX, RECORD_NOUNS, UNIT_MAX, isSelect } from "./fieldLabels";
import type { FieldTier, FieldType, RecordType, SettingsInput } from "./fieldsApi";

export type FieldFailure = Exclude<ApiResult<unknown>, { kind: "ok" }>;

// CF-11: the organisation set counts one record type. The project set counts the project custom
// fields on tasks and on risks/issues together (spec 147 Decision 9).
function setName(tier: FieldTier, recordType: RecordType): string {
  return tier === "organisation" ? `organisation ${RECORD_NOUNS[recordType]} fields` : "project fields of this project";
}

export function limitMessage(tier: FieldTier, recordType: RecordType = "task"): string {
  return `The limit of ${FIELD_LIMITS[tier]} active ${setName(tier, recordType)} is reached. Retire a field first.`;
}

const AUTHORITY: Record<FieldTier, string> = {
  organisation: "Only a service administrator can change organisation fields.",
  project:
    "Only the project owner or a service administrator can change project fields. The fields of an archived project do not change.",
};

export const FIELD_CHANGE_PENDING = "This field is being changed. Try again when the change ends.";

const CONFLICTS: Record<string, string> = {
  revision_conflict: "Someone else changed this field. Close this and open it again to see the current values.",
  field_not_promotable: "Only an active project field can be promoted.",
  // Packet 117: a CF-10 change of the field runs (409 `field_change_pending`, packet 110).
  field_change_pending: FIELD_CHANGE_PENDING,
};

function conflictText(problem: string | null, tier: FieldTier, recordType: RecordType): string {
  if (problem === "field_limit_reached") {
    return limitMessage(tier, recordType);
  }
  return (problem !== null && CONFLICTS[problem]) || "The field changed. Check the list and try again.";
}

// A 401 ends the session elsewhere (onSignedOut), so it has no message here.
export function fieldFailureMessage(result: FieldFailure, tier: FieldTier, recordType: RecordType = "task"): string {
  switch (result.kind) {
    case "forbidden":
      return AUTHORITY[tier];
    case "not-found":
      return "The field or the project was not found. Check the list and try again.";
    case "conflict":
      return conflictText(result.problem, tier, recordType);
    case "invalid":
      return result.items.map((item) => item.msg).join(" ") || "A value is not valid.";
    case "field-refused":
      return result.problem === "field_key_not_available"
        ? "A chosen field is no longer available. Check the list and try again."
        : "The settings are not valid for this field.";
    case "signed-out":
      return "";
    default:
      return "The request failed. Try again.";
  }
}

const PROMOTE_FORBIDDEN =
  "Only a service administrator can promote a project field. The fields of an archived project do not change.";

// CF-14, CF-11: a promotion adds an organisation field, so the server checks the organisation
// limit (AC-23 rule 4). It never applies the project limit or the project authority.
export function promotionFailureMessage(result: FieldFailure, recordType: RecordType = "task"): string {
  if (result.kind === "forbidden") {
    return PROMOTE_FORBIDDEN;
  }
  if (result.kind === "conflict" && result.problem === "revision_conflict") {
    return "The field changed after the preview. Check the new preview, then promote again.";
  }
  return fieldFailureMessage(result, result.kind === "conflict" ? "organisation" : "project", recordType);
}

function optionsMessage(options: SettingsInput["options"]): string | null {
  const list = options ?? [];
  if (list.length > OPTIONS_MAX) {
    return `A select field has at most ${OPTIONS_MAX} options. This field has ${list.length}.`;
  }
  const blank = list.findIndex((option) => option.label.trim() === "");
  if (blank >= 0) {
    return `Option ${blank + 1} needs a label.`;
  }
  const long = list.findIndex((option) => option.label.length > OPTION_LABEL_MAX);
  if (long >= 0) {
    const length = list[long].label.length;
    return `The label of option ${long + 1} has ${length} characters. The limit is ${OPTION_LABEL_MAX}.`;
  }
  return null;
}

// `field_settings_not_valid` names no setting. The form knows what it sent, so it names the
// setting that breaks a limit of packet 084. Else it gives the general refusal.
export function settingsMessage(type: FieldType, settings: SettingsInput): string {
  const general = "The server refused these settings. Check them and try again.";
  if (isSelect(type)) {
    return optionsMessage(settings.options) ?? general;
  }
  if (type === "number" && (settings.unit?.length ?? 0) > UNIT_MAX) {
    return `The unit has ${settings.unit?.length} characters. The limit is ${UNIT_MAX}.`;
  }
  return general;
}

export const OPTION_REMOVAL_MESSAGE =
  "A saved option cannot be removed in this form. Keep the option, or rename it.";
