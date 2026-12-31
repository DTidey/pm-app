// Packet 162 (spec 147 section b, Decision 2, DEC-62.11): the draft of one risk/issue Dialog, its
// local checks and its request body. A create names every field. A managed edit names only the
// changed kind, status and responsible person (AC-11). A correction names only the changed text
// fields with a reason (PUB-01). So the screen never sends a mixed PATCH. The checks count
// characters as the server does and never cut the text.
import {
  type CorrectionBody,
  type ManagedEditBody,
  RISK_ACTION_NOTES_MAX,
  RISK_DESCRIPTION_MAX,
  RISK_REASON_MAX,
  RISK_TITLE_MAX,
  type ResponsiblePerson,
  type RiskIssueCreateBody,
  type RiskIssueView,
  type RiskKind,
  type RiskStatus,
} from "./riskIssuesApi";
import { textErrors } from "./UpdateTextField";

export type RiskAction = "create" | "edit" | "correct" | "withdraw" | "restore";

export interface RiskDraft {
  kind: RiskKind;
  status: RiskStatus;
  person: ResponsiblePerson | null;
  title: string;
  description: string;
  actionNotes: string;
  reason: string;
}

export interface DraftErrors {
  form?: string[];
  title?: string[];
  description?: string[];
  actionNotes?: string[];
  reason?: string[];
}

export function draftOf(record: RiskIssueView | null): RiskDraft {
  return {
    kind: record?.kind ?? "risk",
    status: record?.status ?? "open",
    person: record?.responsible_person ?? null,
    title: record?.title ?? "",
    description: record?.description ?? "",
    actionNotes: record?.action_notes ?? "",
    reason: "",
  };
}

// True when the draft value of `key` differs from the value of the base. A responsible person
// counts by its ID.
function differs(draft: RiskDraft, base: RiskDraft, key: keyof RiskDraft): boolean {
  if (key === "person") {
    return (draft.person?.id ?? null) !== (base.person?.id ?? null);
  }
  return draft[key] !== base[key];
}

// CON-01: after a conflict the newer record becomes the base. A field counts as an edit of the user
// only while its draft value differs from the old base. Every other field takes its value from the
// new base. So the next body names only the edits of the user. A field that the user changed and
// then set back never reverts a change of another user. The reason always stays.
export function rebaseDraft(draft: RiskDraft, oldBase: RiskIssueView | null, next: RiskIssueView): RiskDraft {
  const fresh = draftOf(next);
  const old = draftOf(oldBase);
  const keys = Object.keys(draft) as (keyof RiskDraft)[];
  const kept = (key: keyof RiskDraft) => key === "reason" || differs(draft, old, key);
  return Object.fromEntries(keys.map((key) => [key, kept(key) ? draft[key] : fresh[key]])) as unknown as RiskDraft;
}

// An empty optional text is no text (null), as the server stores it.
function optional(text: string): string | null {
  return text === "" ? null : text;
}

// The length refusal of an optional text, or undefined. A blank optional text is allowed.
function lengthErrors(text: string, max: number, noun: string): string[] | undefined {
  return text.trim() === "" ? undefined : textErrors(text, max, "", noun);
}

function textChecks(draft: RiskDraft): DraftErrors {
  const checks: DraftErrors = {
    title: textErrors(draft.title, RISK_TITLE_MAX, "Enter a title.", "title"),
    description: lengthErrors(draft.description, RISK_DESCRIPTION_MAX, "description"),
    actionNotes: lengthErrors(draft.actionNotes, RISK_ACTION_NOTES_MAX, "action notes text"),
  };
  return checks;
}

export function managedBody(draft: RiskDraft, base: RiskIssueView): ManagedEditBody {
  const body: ManagedEditBody = {};
  if (draft.kind !== base.kind) {
    body.kind = draft.kind;
  }
  if (draft.status !== base.status) {
    body.status = draft.status;
  }
  const personId = draft.person?.id ?? null;
  if (personId !== (base.responsible_person?.id ?? null)) {
    body.responsible_person_id = personId;
  }
  return body;
}

export function correctionBody(draft: RiskDraft, base: RiskIssueView): CorrectionBody {
  const body: CorrectionBody = { reason: draft.reason };
  if (draft.title !== base.title) {
    body.title = draft.title;
  }
  if (optional(draft.description) !== base.description) {
    body.description = optional(draft.description);
  }
  if (optional(draft.actionNotes) !== base.action_notes) {
    body.action_notes = optional(draft.actionNotes);
  }
  return body;
}

export function createBody(draft: RiskDraft): RiskIssueCreateBody {
  const body: RiskIssueCreateBody = { kind: draft.kind, title: draft.title, status: draft.status };
  if (draft.description !== "") {
    body.description = draft.description;
  }
  if (draft.actionNotes !== "") {
    body.action_notes = draft.actionNotes;
  }
  if (draft.person !== null) {
    body.responsible_person_id = draft.person.id;
  }
  return body;
}

// Removes the keys without a message, so an empty object means "no refusal".
function compact(errors: DraftErrors): DraftErrors {
  return Object.fromEntries(Object.entries(errors).filter(([, value]) => value !== undefined)) as DraftErrors;
}

function reasonErrors(draft: RiskDraft): string[] | undefined {
  return textErrors(draft.reason, RISK_REASON_MAX, "Enter a reason.", "reason");
}

// The local refusals of one save. `base` is the record of an edit, a correction or a withdrawal.
export function draftErrors(action: RiskAction, draft: RiskDraft, base: RiskIssueView | null): DraftErrors {
  if (action === "create") {
    return compact(textChecks(draft));
  }
  if (action === "withdraw" || action === "restore") {
    return compact({ reason: reasonErrors(draft) });
  }
  if (base === null) {
    return {};
  }
  if (action === "edit") {
    const unchanged = Object.keys(managedBody(draft, base)).length === 0;
    return unchanged ? { form: ["Change the kind, the status or the responsible person first."] } : {};
  }
  const errors = compact({ ...textChecks(draft), reason: reasonErrors(draft) });
  if (Object.keys(errors).length === 0 && Object.keys(correctionBody(draft, base)).length === 1) {
    return { form: ["Change the title, the description or the action notes first."] };
  }
  return errors;
}
