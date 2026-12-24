// Packet 024: the project board filters (KX-03). The page address holds the assignment mode, the
// selected people and the teams, as IDs and option keys only (DEC-29.5). The title or ID text is
// never in the address or the history state (KX-07): it stays in page memory.
//
// Packet 076: the team board filters (KX-03, DEC-44.9) add the projects and the Project or
// Operational origin. A team board has no team filter. A project board has no project or origin
// filter, so its filters, addresses and requests stay as they were.
//
// Packet 109 (I3-17, CF-13): the custom field filters of both boards (boardFieldFilters.ts). The
// address holds `cf.<key>` values only. The ranges stay in page memory, as the text does.
import {
  type FieldFilterPart,
  appendFieldRanges,
  appendFieldValues,
  fieldSummary,
  parseFieldValues,
} from "./boardFieldFilters";
import { type BoardOrder, orderQuery } from "./boardSort";
import type { FieldDefinition } from "./fieldsApi";
import type { WorkOrigin } from "./myTasksApi";

// Packet 096 (ON-02, ON-03, DEC-52.9): `needs_active` keeps the cards with no active assignee.
export type AssignmentMode = "anyone" | "me" | "unassigned" | "people" | "needs_active";

// Packet 076: the kind of a board. It decides which filters the board offers.
export type BoardKind = "project" | "team";

export interface BoardFilters extends FieldFilterPart {
  text: string;
  assignment: AssignmentMode;
  people: string[];
  teams: string[];
  // Packet 076: team board filters only. Absent on a project board.
  projects?: string[];
  origin?: WorkOrigin;
}

export const NO_FILTERS: BoardFilters = { text: "", assignment: "anyone", people: [], teams: [] };

export const ASSIGNMENT_LABELS: Record<AssignmentMode, string> = {
  anyone: "Anyone",
  me: "Me",
  unassigned: "Unassigned",
  people: "Selected people",
  needs_active: "Needs an active assignee",
};

// Packet 076 (KX-03): "A project filter excludes operational work and explains that result."
export const PROJECT_FILTER_NOTE =
  "A project filter shows project work only. Operational work is not shown while it is set.";

export const TEXT_MAX = 200; // FND-01: the server refuses a longer term
const VALUES_MAX = 50; // the server bound on each list of selected values
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function isMode(value: string | null): value is AssignmentMode {
  return value !== null && Object.hasOwn(ASSIGNMENT_LABELS, value);
}

// Unique valid IDs in lower case and in order, so one filter has one address.
export function cleanIds(values: string[]): string[] {
  const ids = values.filter((value) => UUID.test(value)).map((value) => value.toLowerCase());
  return [...new Set(ids)].sort().slice(0, VALUES_MAX);
}

// The filters of a page address. An unknown mode gives Anyone. Malformed IDs are dropped.
// "Selected people" without a valid person gives Anyone. The address never holds text.
// Packet 076: a team board reads the projects and the origin, and never a team.
export function parseFilters(search: string, board: BoardKind = "project"): BoardFilters {
  const params = new URLSearchParams(search);
  const mode = params.get("assignment");
  const people = cleanIds(params.getAll("assignee"));
  let assignment: AssignmentMode = isMode(mode) ? mode : "anyone";
  if (assignment === "people" && people.length === 0) {
    assignment = "anyone";
  }
  const fieldValues = parseFieldValues(params);
  const shared = {
    text: "",
    assignment,
    people: assignment === "people" ? people : [],
    ...(Object.keys(fieldValues).length > 0 && { fieldValues }),
  };
  if (board === "project") {
    return { ...shared, teams: cleanIds(params.getAll("team")) };
  }
  const origin = params.get("origin");
  return {
    ...shared,
    teams: [],
    projects: cleanIds(params.getAll("project")),
    ...((origin === "project" || origin === "operational") && { origin }),
  };
}

// The text as the server reads it: without the outer spaces.
export function trimmedText(filters: BoardFilters): string {
  return filters.text.trim();
}

function idParams(filters: BoardFilters): URLSearchParams {
  const params = new URLSearchParams();
  if (filters.assignment !== "anyone") {
    params.set("assignment", filters.assignment);
  }
  for (const person of filters.assignment === "people" ? filters.people : []) {
    params.append("assignee", person);
  }
  for (const team of filters.teams) {
    params.append("team", team);
  }
  for (const project of filters.projects ?? []) {
    params.append("project", project);
  }
  if (filters.origin !== undefined) {
    params.set("origin", filters.origin);
  }
  appendFieldValues(params, filters);
  return params;
}

// The filter part of the page address, without "?". No text (KX-07).
export function filterQuery(filters: BoardFilters): string {
  return idParams(filters).toString();
}

// The filter part of an API request, without "?". It adds the text term.
export function apiFilterQuery(filters: BoardFilters): string {
  const params = idParams(filters);
  appendFieldRanges(params, filters); // packet 109: in the request, never in the address
  const text = trimmedText(filters);
  if (text !== "") {
    params.set("q", text);
  }
  return params.toString();
}

// Two filters with the same key give the same server answer.
export function filterKey(filters: BoardFilters): string {
  return apiFilterQuery(filters);
}

export function isFiltered(filters: BoardFilters): boolean {
  return filterKey(filters) !== "";
}

// The query of a board address: the sort keys, then the filter keys.
export function pageQuery(order: BoardOrder, filters: BoardFilters): string {
  return [orderQuery(order), filterQuery(filters)].filter((part) => part !== "").join("&");
}

interface Named {
  id: string;
  name: string;
}

function names(
  ids: string[],
  options: Named[] | null,
  noun: string,
  plural: string,
  unknown = `Unknown ${noun}`,
): string {
  if (options === null) {
    return `${ids.length} ${ids.length === 1 ? noun : plural}`;
  }
  const known = new Map(options.map((option) => [option.id, option.name || "Unnamed user"]));
  return ids.map((id) => known.get(id) ?? unknown).join(" or ");
}

// Packet 076 round 3: the API accepts a readable project that holds no task of this team board,
// and the choices list only projects with tasks here. The summary says so, not "unknown".
const UNLISTED_PROJECT = "a project with no task on this board";

const ORIGIN_SUMMARY: Record<WorkOrigin, string> = {
  project: "project work only",
  operational: "operational work only",
};

// Packet 109: the custom field labels and the person names that the summary can show.
export interface FieldNames {
  fields: FieldDefinition[] | null;
  people: ReadonlyMap<string, string>;
}

// KX-01: the applied-filter summary. Names come from the loaded options, if any.
export function filterSummary(
  filters: BoardFilters,
  people: Named[] | null,
  teams: Named[] | null,
  projects: Named[] | null = null,
  fields: FieldNames | null = null,
): string {
  const parts: string[] = [];
  const text = trimmedText(filters);
  if (text !== "") {
    parts.push(`title or ID contains "${text}"`);
  }
  if (filters.assignment === "me") {
    parts.push("assigned to me");
  } else if (filters.assignment === "unassigned") {
    parts.push("unassigned");
  } else if (filters.assignment === "needs_active") {
    parts.push("needs an active assignee");
  } else if (filters.assignment === "people") {
    parts.push(`assigned to ${names(filters.people, people, "person", "people")}`);
  }
  if (filters.teams.length > 0) {
    parts.push(`team ${names(filters.teams, teams, "team", "teams")}`);
  }
  const chosen = filters.projects ?? [];
  if (chosen.length > 0) {
    parts.push(`project ${names(chosen, projects, "project", "projects", UNLISTED_PROJECT)}`);
  }
  if (filters.origin !== undefined) {
    parts.push(ORIGIN_SUMMARY[filters.origin]);
  }
  parts.push(...fieldSummary(filters, fields?.fields ?? null, fields?.people ?? new Map()));
  return parts.length === 0 ? "No filters." : `Filters: ${parts.join(", ")}.`;
}
