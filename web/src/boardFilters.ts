// Packet 024: the project board filters (KX-03). The page address holds the assignment mode, the
// selected people and the teams, as IDs and option keys only (DEC-29.5). The title or ID text is
// never in the address or the history state (KX-07): it stays in page memory.
import { type BoardOrder, orderQuery } from "./boardSort";

export type AssignmentMode = "anyone" | "me" | "unassigned" | "people";

export interface BoardFilters {
  text: string;
  assignment: AssignmentMode;
  people: string[];
  teams: string[];
}

export const NO_FILTERS: BoardFilters = { text: "", assignment: "anyone", people: [], teams: [] };

export const ASSIGNMENT_LABELS: Record<AssignmentMode, string> = {
  anyone: "Anyone",
  me: "Me",
  unassigned: "Unassigned",
  people: "Selected people",
};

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
export function parseFilters(search: string): BoardFilters {
  const params = new URLSearchParams(search);
  const mode = params.get("assignment");
  const people = cleanIds(params.getAll("assignee"));
  let assignment: AssignmentMode = isMode(mode) ? mode : "anyone";
  if (assignment === "people" && people.length === 0) {
    assignment = "anyone";
  }
  return {
    text: "",
    assignment,
    people: assignment === "people" ? people : [],
    teams: cleanIds(params.getAll("team")),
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
  return params;
}

// The filter part of the page address, without "?". No text (KX-07).
export function filterQuery(filters: BoardFilters): string {
  return idParams(filters).toString();
}

// The filter part of an API request, without "?". It adds the text term.
export function apiFilterQuery(filters: BoardFilters): string {
  const params = idParams(filters);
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

function names(ids: string[], options: Named[] | null, noun: string, plural: string): string {
  if (options === null) {
    return `${ids.length} ${ids.length === 1 ? noun : plural}`;
  }
  const known = new Map(options.map((option) => [option.id, option.name || "Unnamed user"]));
  return ids.map((id) => known.get(id) ?? `Unknown ${noun}`).join(" or ");
}

// KX-01: the applied-filter summary. Names come from the loaded options, if any.
export function filterSummary(
  filters: BoardFilters,
  people: Named[] | null,
  teams: Named[] | null,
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
  } else if (filters.assignment === "people") {
    parts.push(`assigned to ${names(filters.people, people, "person", "people")}`);
  }
  if (filters.teams.length > 0) {
    parts.push(`team ${names(filters.teams, teams, "team", "teams")}`);
  }
  return parts.length === 0 ? "No filters." : `Filters: ${parts.join(", ")}.`;
}
