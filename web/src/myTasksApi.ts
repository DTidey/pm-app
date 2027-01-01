// Packet 024: the My tasks routes (MY-01) and the My tasks filters in the page address. The
// address holds state keys, IDs and the origin key only (DEC-29.5).
import { type ApiResult, type Interaction, requestJson } from "./api";
import { cleanIds } from "./boardFilters";
import { INCLUDE_ARCHIVED_QUERY, includesArchived } from "./IncludeArchived";
import { type ArchiveLabel, WORKFLOW_STATES, type WorkflowState } from "./labels";

export type WorkOrigin = "project" | "operational";

export interface MyTask {
  id: string;
  display_id: string;
  title: string;
  status: WorkflowState;
  team: { id: string; name: string };
  project: { id: string; display_id: string; name: string } | null;
  // Packet 157 (D-06): why the task is effectively archived. Optional for older fixtures.
  archive_labels?: ArchiveLabel[];
}

export interface MyTaskPage {
  items: MyTask[];
  total: number;
  next_cursor: string | null;
}

export interface MyTaskOptions {
  teams: { id: string; name: string }[];
  projects: { id: string; display_id: string; name: string }[];
}

export interface MyTaskFilters {
  states: WorkflowState[];
  teams: string[];
  projects: string[];
  origin: WorkOrigin | null;
  // Packet 167 (MY-01, DEC-62.5): the explicit archive inclusion. Absent or false: Unarchived only.
  includeArchived?: boolean;
}

// MY-01: the default leaves Done out. Done comes only when the user checks it.
export const DEFAULT_STATES: WorkflowState[] = ["todo", "in_progress", "blocked"];
export const DEFAULT_MY_FILTERS: MyTaskFilters = {
  states: DEFAULT_STATES,
  teams: [],
  projects: [],
  origin: null,
};

export const ORIGIN_LABELS: Record<WorkOrigin, string> = {
  project: "Project work",
  operational: "Operational work",
};

function isState(value: string): value is WorkflowState {
  return (WORKFLOW_STATES as string[]).includes(value);
}

// The filters of a page address. Unknown values are dropped. No valid state gives the default.
export function parseMyFilters(search: string): MyTaskFilters {
  const params = new URLSearchParams(search);
  const named = params.getAll("state").filter(isState);
  const origin = params.get("origin");
  return {
    states: named.length === 0 ? DEFAULT_STATES : WORKFLOW_STATES.filter((s) => named.includes(s)),
    teams: cleanIds(params.getAll("team")),
    projects: cleanIds(params.getAll("project")),
    origin: origin === "project" || origin === "operational" ? origin : null,
    ...(includesArchived(search) ? { includeArchived: true } : {}),
  };
}

function isDefaultStates(states: WorkflowState[]): boolean {
  return states.length === DEFAULT_STATES.length && DEFAULT_STATES.every((s) => states.includes(s));
}

// The filter query, without "?". The same for the page address and the API. Defaults add nothing.
export function myFilterQuery(filters: MyTaskFilters): string {
  const params = new URLSearchParams();
  if (!isDefaultStates(filters.states)) {
    for (const state of WORKFLOW_STATES.filter((s) => filters.states.includes(s))) {
      params.append("state", state);
    }
  }
  for (const team of filters.teams) {
    params.append("team", team);
  }
  for (const project of filters.projects) {
    params.append("project", project);
  }
  if (filters.origin !== null) {
    params.set("origin", filters.origin);
  }
  const query = params.toString();
  if (filters.includeArchived !== true) {
    return query;
  }
  return query === "" ? INCLUDE_ARCHIVED_QUERY : `${query}&${INCLUDE_ARCHIVED_QUERY}`;
}

export function getMyTasks(
  filters: MyTaskFilters,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<MyTaskPage>> {
  const query = [myFilterQuery(filters), "limit=50"];
  if (cursor !== null) {
    query.push(`cursor=${encodeURIComponent(cursor)}`);
  }
  const path = `/api/v1/my-tasks?${query.filter((part) => part !== "").join("&")}`;
  return requestJson<MyTaskPage>(path, { interaction });
}

// Packet 167 (D-06): under Include archived, the options also hold archived projects.
export function getMyTaskOptions(
  interaction: Interaction,
  includeArchived = false,
): Promise<ApiResult<MyTaskOptions>> {
  const query = includeArchived ? `?${INCLUDE_ARCHIVED_QUERY}` : "";
  return requestJson<MyTaskOptions>(`/api/v1/my-tasks/filter-options${query}`, { interaction });
}
