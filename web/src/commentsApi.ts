// Packet 082 (spec 065 section b, CO-01, AC-09): the comment routes of packet 077 for the
// Discussion section of the task page. The list is oldest first (DEC-52.4). An edit sends the
// revision of the comment in `If-Match` (CON-01). Hide and unhide are for administrators only.
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { Page, TaskComment } from "./taskApi";

// DEC-52.13: a comment body has at most 10,000 characters. The server counts code points.
export const COMMENT_MAX = 10_000;

// The API default page size (50) and its maximum (200).
export const COMMENT_PAGE = 50;
export const COMMENT_PAGE_MAX = 200;

// An ID that `encodeURIComponent` cannot encode (an unpaired surrogate) is a failure, not an
// exception (packet 013 rule).
function path(prefix: string, id: string, suffix: string): string | null {
  try {
    return `/api/v1/${prefix}/${encodeURIComponent(id)}${suffix}`;
  } catch {
    return null;
  }
}

function failed<T>(): Promise<ApiResult<T>> {
  return Promise.resolve({ kind: "failed" });
}

// The number of characters as the server counts them (code points, not UTF-16 units).
export function commentLength(text: string): number {
  return [...text].length;
}

export function listComments(
  taskId: string,
  limit: number,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<Page<TaskComment>>> {
  const query = cursor === null ? `?limit=${limit}` : `?limit=${limit}&cursor=${encodeURIComponent(cursor)}`;
  const target = path("tasks", taskId, `/comments${query}`);
  return target === null ? failed() : requestJson<Page<TaskComment>>(target, { interaction });
}

export function addComment(taskId: string, body: string, csrfToken: string): Promise<ApiResult<TaskComment>> {
  const target = path("tasks", taskId, "/comments");
  if (target === null) {
    return failed();
  }
  return requestJson<TaskComment>(target, { interaction: "user", method: "POST", csrfToken, body: { body } });
}

export function editComment(
  commentId: string,
  revision: number,
  body: string,
  csrfToken: string,
): Promise<ApiResult<TaskComment>> {
  const target = path("comments", commentId, "");
  if (target === null) {
    return failed();
  }
  return requestJson<TaskComment>(target, {
    interaction: "user",
    method: "PATCH",
    csrfToken,
    ifMatch: revision,
    body: { body },
  });
}

export function setCommentHidden(
  commentId: string,
  hidden: boolean,
  csrfToken: string,
): Promise<ApiResult<TaskComment>> {
  const target = path("comments", commentId, hidden ? "/hide" : "/unhide");
  if (target === null) {
    return failed();
  }
  return requestJson<TaskComment>(target, { interaction: "user", method: "POST", csrfToken });
}

// The `current` comment of a 409 `revision_conflict` body, as the server sent it.
export function isComment(value: unknown, commentId: string): value is TaskComment {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const record = value as Partial<TaskComment>;
  return record.id === commentId && typeof record.revision === "number" && typeof record.hidden === "boolean";
}
