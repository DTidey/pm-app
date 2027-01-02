// Packet 162 (spec 147 section b, I4-08): the risk/issue routes of packet 159. Every write is a user
// action (SES-01 item 3). A managed edit, a correction and a withdrawal send `If-Match` with the
// risk/issue revision (CON-01). A restoration takes no `If-Match` (spec 159).
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { RecordFieldValue } from "./RecordFields";
import type { ListPage } from "./usePagedList";

// DEC-62.11: the limits, in characters (code points), as the server counts them.
export const RISK_TITLE_MAX = 250;
export const RISK_DESCRIPTION_MAX = 20_000;
export const RISK_ACTION_NOTES_MAX = 10_000;
export const RISK_REASON_MAX = 500;

export type RiskKind = "risk" | "issue";
export type RiskStatus = "open" | "in_progress" | "closed";

export const RISK_KINDS: readonly RiskKind[] = ["risk", "issue"];
export const RISK_STATUSES: readonly RiskStatus[] = ["open", "in_progress", "closed"];

export const KIND_LABELS: Record<RiskKind, string> = { risk: "Risk", issue: "Issue" };
export const RISK_STATUS_LABELS: Record<RiskStatus, string> = {
  open: "Open",
  in_progress: "In progress",
  closed: "Closed",
};

export interface UserRef {
  id: string;
  name: string;
}

// DEC-10: `active` is false for a suspended user. The screen shows "No longer active".
export interface ResponsiblePerson {
  id: string;
  name: string;
  active: boolean;
}

// AC-20: only the administrator list sets `withdrawal`.
export interface RiskWithdrawal {
  withdrawn_at: string;
  withdrawn_by: UserRef;
  reason: string | null;
}

export interface RiskIssueView {
  id: string;
  project_id: string;
  display_id: string;
  kind: RiskKind;
  title: string;
  description: string | null;
  status: RiskStatus;
  responsible_person: ResponsiblePerson | null;
  action_notes: string | null;
  edited_at: string | null;
  created_at: string;
  created_by: UserRef;
  updated_at: string;
  revision: number;
  withdrawn: boolean;
  withdrawal: RiskWithdrawal | null;
  // Packet 168 (spec 147 section f, Decision 17 A): the readable fields with their values and
  // their embedded labels. Optional for older fixtures.
  custom_values?: RecordFieldValue[];
}

export interface RiskIssuePage extends ListPage<RiskIssueView> {
  total: number;
}

// The register filters of spec 147 section b. `unresolved` sends no status: the server default is
// Open and In Progress. `all` names the three statuses.
export type StatusFilter = "unresolved" | RiskStatus | "all";
export type KindFilter = "all" | RiskKind;

export interface RegisterFilters {
  kind: KindFilter;
  status: StatusFilter;
}

function after(cursor: string | null): string[] {
  return cursor === null ? [] : [`cursor=${encodeURIComponent(cursor)}`];
}

function statusParams(status: StatusFilter): string[] {
  if (status === "unresolved") {
    return [];
  }
  const names = status === "all" ? RISK_STATUSES : [status];
  return names.map((name) => `status=${name}`);
}

function query(params: string[]): string {
  return params.length === 0 ? "" : `?${params.join("&")}`;
}

// DEC-10: the register, newest display number first. `includeWithdrawn` is the administrator list
// (AC-20). Without a status it holds every status there, so the filters do not apply to it.
export function listRiskIssues(
  projectId: string,
  filters: RegisterFilters | null,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<RiskIssuePage>> {
  const base = `/api/v1/projects/${encodeURIComponent(projectId)}/risks-issues`;
  const params =
    filters === null
      ? ["include_withdrawn=true"]
      : [...(filters.kind === "all" ? [] : [`kind=${filters.kind}`]), ...statusParams(filters.status)];
  return requestJson<RiskIssuePage>(`${base}${query([...params, ...after(cursor)])}`, { interaction });
}

export interface RiskIssueCreateBody {
  kind: RiskKind;
  title: string;
  description?: string;
  status: RiskStatus;
  responsible_person_id?: string;
  action_notes?: string;
  // Packet 172 (CF-05): the values of the organisation and project risk/issue fields, by key.
  custom_values?: Record<string, unknown>;
}

export function createRiskIssue(
  projectId: string,
  body: RiskIssueCreateBody,
  csrfToken: string,
): Promise<ApiResult<RiskIssueView>> {
  return requestJson<RiskIssueView>(`/api/v1/projects/${encodeURIComponent(projectId)}/risks-issues`, {
    interaction: "user",
    method: "POST",
    csrfToken,
    body,
  });
}

// Spec 147 section b, Decision 2: a managed edit names only managed fields, a correction only text
// fields with a reason. Null clears the responsible person, the description or the action notes.
export interface ManagedEditBody {
  kind?: RiskKind;
  status?: RiskStatus;
  responsible_person_id?: string | null;
  // Packet 168: custom values are a managed edit. The named keys only, null clears one key.
  custom_values?: Record<string, unknown>;
}

export interface CorrectionBody {
  title?: string;
  description?: string | null;
  action_notes?: string | null;
  reason: string;
}

function recordPath(riskIssueId: string, action = ""): string {
  return `/api/v1/risks-issues/${encodeURIComponent(riskIssueId)}${action === "" ? "" : `/${action}`}`;
}

// AC-02, AC-04: every reader of the project. A withdrawn record is a missing record for every reader
// who is not an administrator (AC-20).
export function getRiskIssue(riskIssueId: string, interaction: Interaction): Promise<ApiResult<RiskIssueView>> {
  return requestJson<RiskIssueView>(recordPath(riskIssueId), { interaction });
}

export function patchRiskIssue(
  riskIssueId: string,
  revision: number,
  body: ManagedEditBody | CorrectionBody,
  csrfToken: string,
): Promise<ApiResult<RiskIssueView>> {
  return requestJson<RiskIssueView>(recordPath(riskIssueId), {
    interaction: "user",
    method: "PATCH",
    csrfToken,
    ifMatch: revision,
    body,
  });
}

// `204`: no body, because only administrators read withdrawn content (AC-20).
export function withdrawRiskIssue(
  riskIssueId: string,
  revision: number,
  reason: string,
  csrfToken: string,
): Promise<ApiResult<undefined>> {
  return requestJson<undefined>(recordPath(riskIssueId, "withdraw"), {
    interaction: "user",
    method: "POST",
    csrfToken,
    ifMatch: revision,
    body: { reason },
  });
}

export function restoreRiskIssue(riskIssueId: string, reason: string, csrfToken: string): Promise<ApiResult<RiskIssueView>> {
  return requestJson<RiskIssueView>(recordPath(riskIssueId, "restore"), {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: { reason },
  });
}

export type RiskRevisionKind = "created" | "corrected" | "withdrawn" | "restored";

export interface RiskRevisionView {
  id: string;
  kind: RiskRevisionKind;
  title: string;
  description: string | null;
  action_notes: string | null;
  reason: string | null;
  actor: UserRef;
  occurred_at: string;
}

// AC-20: administrators only, oldest first.
export function listRiskRevisions(
  riskIssueId: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<ListPage<RiskRevisionView>>> {
  return requestJson<ListPage<RiskRevisionView>>(`${recordPath(riskIssueId, "revisions")}${query(after(cursor))}`, {
    interaction,
  });
}

interface ValueChange {
  from_value: string;
  to_value: string;
}

interface PersonChange {
  from_person: ResponsiblePerson | null;
  to_person: ResponsiblePerson | null;
}

interface RiskHistoryBase {
  id: string;
  occurred_at: string;
  actor: UserRef;
}

// CF-12: the entries hold field names, kinds, statuses and people, never text or a reason.
export type RiskHistoryEntry =
  | (RiskHistoryBase & {
      action: "risk_issue.created";
      kind: RiskKind;
      status: RiskStatus;
      responsible_person: ResponsiblePerson | null;
    })
  | (RiskHistoryBase & {
      action: "risk_issue.edited";
      fields: string[];
      kind: ValueChange | null;
      status: ValueChange | null;
      responsible_person: PersonChange | null;
    })
  | (RiskHistoryBase & { action: "risk_issue.corrected"; fields: string[] })
  | (RiskHistoryBase & { action: "risk_issue.withdrawn" })
  | (RiskHistoryBase & { action: "risk_issue.restored" });

// CF-12: the owner and administrators, newest first.
export function listRiskHistory(
  riskIssueId: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<ListPage<RiskHistoryEntry>>> {
  return requestJson<ListPage<RiskHistoryEntry>>(`${recordPath(riskIssueId, "history")}${query(after(cursor))}`, {
    interaction,
  });
}

export interface Candidate {
  id: string;
  name: string;
}

// DEC-10, Decision 10: the owner and administrators, 20 to a page in name order.
export function listResponsibleCandidates(
  projectId: string,
  text: string,
  cursor: string | null,
): Promise<ApiResult<ListPage<Candidate>>> {
  const params = [...(text === "" ? [] : [`q=${encodeURIComponent(text)}`]), ...after(cursor)];
  return requestJson<ListPage<Candidate>>(
    `/api/v1/projects/${encodeURIComponent(projectId)}/responsible-candidates${query(params)}`,
    { interaction: "user" },
  );
}

// True when `value` is a risk/issue record of `riskIssueId`, for example the `current` of a 409.
export function isRiskIssueView(value: unknown, riskIssueId: string): value is RiskIssueView {
  const record = value as Partial<RiskIssueView> | null;
  return (
    typeof record === "object" &&
    record !== null &&
    record.id === riskIssueId &&
    typeof record.title === "string" &&
    typeof record.revision === "number"
  );
}

// The name of a responsible person, with "No longer active" for a suspended user (spec 147 b).
export function personText(person: ResponsiblePerson | null): string {
  if (person === null) {
    return "Not set";
  }
  const name = person.name === "" ? "Unnamed user" : person.name;
  return person.active ? name : `${name} (No longer active)`;
}
