// Packet 031: the notification inbox routes (NT-01-NT-03, AC-21). The server decides every row,
// label and count with current task access (NT-02). The address never holds the filter.
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { WorkflowState } from "./labels";

export type InboxState = "all" | "unread";

// Packet 088 (DEC-42.3): a workflow-state change and a new comment. `to_state` is the destination
// state of a `status` row, from its event. It is null for the other kinds.
export interface InboxItem {
  id: string;
  kind: "assignment" | "status" | "comment";
  to_state: WorkflowState | null;
  created_at: string;
  read: boolean;
  actor: { id: string; name: string };
  task: { id: string; display_id: string; title: string };
}

export interface InboxPage {
  items: InboxItem[];
  total: number;
  next_cursor: string | null;
}

export const INBOX_PAGE_SIZE = 50;
const BASE = "/api/v1/me/notifications";
export const UNREAD_COUNT_PATH = `${BASE}/unread-count`;

export function getInboxPage(
  state: InboxState,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<InboxPage>> {
  const query = [`state=${state}`, `limit=${INBOX_PAGE_SIZE}`];
  if (cursor !== null) {
    query.push(`cursor=${encodeURIComponent(cursor)}`);
  }
  return requestJson<InboxPage>(`${BASE}?${query.join("&")}`, { interaction });
}

// SES-01 item 4: the count route is `background`. It never sends the marker.
export function getUnreadCount(): Promise<ApiResult<{ unread: number }>> {
  return requestJson<{ unread: number }>(UNREAD_COUNT_PATH, { interaction: "background" });
}

export function markRead(id: string, csrfToken: string): Promise<ApiResult<undefined>> {
  const path = `${BASE}/${encodeURIComponent(id)}/read`;
  return requestJson<undefined>(path, { interaction: "user", method: "POST", csrfToken });
}

export function markAllRead(csrfToken: string): Promise<ApiResult<undefined>> {
  return requestJson<undefined>(`${BASE}/read-all`, {
    interaction: "user",
    method: "POST",
    csrfToken,
  });
}
