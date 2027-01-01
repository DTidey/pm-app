// Packet 037: the global search route (FND-01). The term goes to the API only, never into the
// page address or the history state (DEC-29.5).
import { type ApiResult, type Interaction, requestJson } from "./api";
import { INCLUDE_ARCHIVED_QUERY } from "./IncludeArchived";
import type { ArchiveLabel, WorkflowState } from "./labels";

// FND-01: the 200-character query limit. The server checks it on the trimmed term.
export const TERM_MAX = 200;

export interface SearchProject {
  type: "project";
  id: string;
  display_id: string;
  name: string;
  // Packet 167 (D-06): true only under Include archived. Optional for older fixtures.
  archived?: boolean;
}

export interface SearchTask {
  type: "task";
  id: string;
  display_id: string;
  title: string;
  status: WorkflowState;
  team: { id: string; name: string };
  project: { id: string; display_id: string; name: string } | null;
  // Packet 157 (D-06): why the task is effectively archived. Optional for older fixtures.
  archive_labels?: ArchiveLabel[];
}

export type SearchResult = SearchProject | SearchTask;

export interface SearchPage {
  items: SearchResult[];
  total: number;
  next_cursor: string | null;
}

export function searchRecords(
  term: string,
  cursor: string | null,
  interaction: Interaction,
  includeArchived = false,
): Promise<ApiResult<SearchPage>> {
  const query = [`q=${encodeURIComponent(term)}`, "limit=50"];
  if (cursor !== null) {
    query.push(`cursor=${encodeURIComponent(cursor)}`);
  }
  if (includeArchived) {
    query.push(INCLUDE_ARCHIVED_QUERY); // packet 167 (FND-01, DEC-62.5)
  }
  return requestJson<SearchPage>(`/api/v1/search?${query.join("&")}`, { interaction });
}
