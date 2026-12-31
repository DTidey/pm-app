// Packet 096 (BK-01, BK-02, DEC-52.7): the bulk routes of packet 087. The body holds the selected
// task IDs only, never a filter. The write sends the `change_revision` of each task that the
// preview returned, in the same order. Packet 161 (BK-01, DEC-52.5): the archive of Done tasks.
import { type ApiResult, requestJson } from "./api";
import type { Person } from "./boardApi";

export const BULK_MAX = 100; // C (BK-01)

export type BulkAction =
  | { action: "replace_assignee"; remove_user_id: string; add_user_id?: string }
  | { action: "change_team"; team_id: string }
  | { action: "archive" };

export type BulkBody = BulkAction & { task_ids: string[] };

export interface BulkItem {
  task_id: string;
  display_id: string;
  change_revision: number;
  changed: boolean;
  team: { id: string; name: string };
  assignees: Person[];
}

export interface BulkResult {
  action: BulkAction["action"];
  count: number;
  changed_count: number;
  items: BulkItem[];
}

// A request function: `requestJson` on the boards, `adminRequest` on the administration pages.
export type Requester = <T>(
  path: string,
  options: { interaction: "user"; method: "POST"; csrfToken: string; body: unknown },
) => Promise<ApiResult<T>>;

export function previewBulk(
  body: BulkBody,
  csrfToken: string,
  request: Requester = requestJson,
): Promise<ApiResult<BulkResult>> {
  return request<BulkResult>("/api/v1/tasks/bulk/preview", {
    interaction: "user",
    method: "POST",
    csrfToken,
    body,
  });
}

// DEC-52.7: the revisions of the preview, item by item.
export function runBulk(
  body: BulkBody,
  preview: BulkResult,
  csrfToken: string,
  request: Requester = requestJson,
): Promise<ApiResult<BulkResult>> {
  const change_revisions = preview.items.map((item) => item.change_revision);
  return request<BulkResult>("/api/v1/tasks/bulk", {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: { ...body, change_revisions },
  });
}
