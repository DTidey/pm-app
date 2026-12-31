// Packet 160 (spec 147 section c, I4-06): the progress update routes of packet 155. Every write is
// a user action (SES-01 item 3). A correction and a withdrawal send `If-Match` with the update
// revision (CON-01). A restoration takes no `If-Match` (spec 155).
import { type ApiResult, type Interaction, requestJson } from "./api";

// DEC-62.11: the body and reason limits, in characters (code points), as the server counts them.
export const UPDATE_BODY_MAX = 10_000;
export const UPDATE_REASON_MAX = 500;

export interface UserRef {
  id: string;
  name: string;
}

// AC-20: only the administrator list sets `withdrawal`.
export interface Withdrawal {
  withdrawn_at: string;
  withdrawn_by: UserRef;
  reason: string | null;
}

export interface UpdateView {
  id: string;
  project_id: string;
  author: UserRef;
  progress_published_at: string;
  edited_at: string | null;
  body: string;
  revision: number;
  withdrawn: boolean;
  withdrawal: Withdrawal | null;
}

export interface UpdatePage {
  items: UpdateView[];
  total: number;
  next_cursor: string | null;
}

export type RevisionKind = "published" | "corrected" | "withdrawn" | "restored";

export interface RevisionView {
  id: string;
  kind: RevisionKind;
  body: string;
  reason: string | null;
  actor: UserRef;
  occurred_at: string;
}

export interface RevisionPage {
  items: RevisionView[];
  total: number;
  next_cursor: string | null;
}

function after(cursor: string | null, first: "?" | "&"): string {
  return cursor === null ? "" : `${first}cursor=${encodeURIComponent(cursor)}`;
}

// PUB-02: newest first. `includeWithdrawn` is the administrator list (AC-20).
export function listUpdates(
  projectId: string,
  cursor: string | null,
  includeWithdrawn: boolean,
  interaction: Interaction,
): Promise<ApiResult<UpdatePage>> {
  const base = `/api/v1/projects/${encodeURIComponent(projectId)}/updates`;
  const path = includeWithdrawn ? `${base}?include_withdrawn=true${after(cursor, "&")}` : `${base}${after(cursor, "?")}`;
  return requestJson<UpdatePage>(path, { interaction });
}

export function publishUpdate(projectId: string, body: string, csrfToken: string): Promise<ApiResult<UpdateView>> {
  return requestJson<UpdateView>(`/api/v1/projects/${encodeURIComponent(projectId)}/updates`, {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: { body },
  });
}

function updatePath(updateId: string, action: string): string {
  return `/api/v1/progress-updates/${encodeURIComponent(updateId)}/${action}`;
}

export function correctUpdate(
  updateId: string,
  revision: number,
  body: string,
  reason: string,
  csrfToken: string,
): Promise<ApiResult<UpdateView>> {
  return requestJson<UpdateView>(updatePath(updateId, "correct"), {
    interaction: "user",
    method: "POST",
    csrfToken,
    ifMatch: revision,
    body: { body, reason },
  });
}

// `204`: no body, because only administrators read withdrawn content (AC-20).
export function withdrawUpdate(
  updateId: string,
  revision: number,
  reason: string,
  csrfToken: string,
): Promise<ApiResult<undefined>> {
  return requestJson<undefined>(updatePath(updateId, "withdraw"), {
    interaction: "user",
    method: "POST",
    csrfToken,
    ifMatch: revision,
    body: { reason },
  });
}

export function restoreUpdate(updateId: string, reason: string, csrfToken: string): Promise<ApiResult<UpdateView>> {
  return requestJson<UpdateView>(updatePath(updateId, "restore"), {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: { reason },
  });
}

// AC-20: administrators only, oldest first.
export function listRevisions(
  updateId: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<RevisionPage>> {
  return requestJson<RevisionPage>(`${updatePath(updateId, "revisions")}${after(cursor, "?")}`, { interaction });
}

// True when `value` is an update record of `updateId`, for example the `current` of a 409.
export function isUpdateView(value: unknown, updateId: string): value is UpdateView {
  const record = value as Partial<UpdateView> | null;
  return (
    typeof record === "object" &&
    record !== null &&
    record.id === updateId &&
    typeof record.body === "string" &&
    typeof record.revision === "number"
  );
}
