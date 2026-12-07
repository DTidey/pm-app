// Packet 024 AC11, AC13: the board filters in the page address and in API requests.
import { expect, test } from "vitest";

import {
  NO_FILTERS,
  apiFilterQuery,
  filterQuery,
  filterSummary,
  isFiltered,
  pageQuery,
  parseFilters,
} from "./boardFilters";
import { MANUAL_ORDER } from "./boardSort";

const A = "0190d000-0000-7000-8000-00000000000a";
const B = "0190d000-0000-7000-8000-00000000000b";

test("an empty address has no filters", () => {
  expect(parseFilters("")).toEqual(NO_FILTERS);
  expect(isFiltered(NO_FILTERS)).toBe(false);
  expect(filterQuery(NO_FILTERS)).toBe("");
  expect(apiFilterQuery(NO_FILTERS)).toBe("");
});

test("the address gives the mode, the people and the teams, unique, sorted and in lower case", () => {
  const search = `?assignment=people&assignee=${B}&assignee=${A.toUpperCase()}&assignee=${B}&team=${A}`;
  expect(parseFilters(search)).toEqual({ text: "", assignment: "people", people: [A, B], teams: [A] });
});

// AC13 adversarial: the address never gives text, and bad values are dropped
test.each([
  ["?q=secret", NO_FILTERS],
  ["?assignment=everyone", NO_FILTERS],
  ["?assignment=people", NO_FILTERS],
  ["?assignment=people&assignee=not-a-uuid", NO_FILTERS],
  [`?assignment=me&assignee=${A}`, { ...NO_FILTERS, assignment: "me" }],
  ["?team=../../api&team=1", NO_FILTERS],
])("the address %s gives %j", (search, expected) => {
  expect(parseFilters(search)).toEqual(expected);
});

// AC11, AC13 (KX-07): the page address never holds the text. The API request does, trimmed.
test("the text goes to the API only", () => {
  const filters = { text: "  50%_off & more ", assignment: "me" as const, people: [], teams: [A] };
  expect(filterQuery(filters)).toBe(`assignment=me&team=${A}`);
  expect(pageQuery(MANUAL_ORDER, filters)).toBe(`assignment=me&team=${A}`);
  expect(pageQuery({ sort: "title", dir: "desc" }, filters)).toBe(
    `sort=title&dir=desc&assignment=me&team=${A}`,
  );
  const api = new URLSearchParams(apiFilterQuery(filters));
  expect(api.get("q")).toBe("50%_off & more");
  expect(isFiltered({ ...NO_FILTERS, text: "   " })).toBe(false);
});

// AC11 (KX-01): the applied-filter summary
test("the summary names the applied filters", () => {
  expect(filterSummary(NO_FILTERS, null, null)).toBe("No filters.");
  const filters = { text: "docs", assignment: "people" as const, people: [A, B], teams: [A] };
  expect(filterSummary(filters, null, null)).toBe(
    'Filters: title or ID contains "docs", assigned to 2 people, team 1 team.',
  );
  const people = [
    { id: A, name: "Ada" },
    { id: B, name: "" },
  ];
  expect(filterSummary(filters, people, [{ id: A, name: "Platform" }])).toBe(
    'Filters: title or ID contains "docs", assigned to Ada or Unnamed user, team Platform.',
  );
  expect(filterSummary({ ...NO_FILTERS, assignment: "unassigned" }, null, null)).toBe(
    "Filters: unassigned.",
  );
});
