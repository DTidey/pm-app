// Packet 109 AC1, AC2, AC4 and AC5: the custom field filter and sort model (CF-13, CF-15, KX-11,
// DEC-29.5, Decision 13). AT-61 and AT-97 (screen cases).
import { expect, test } from "vitest";

import {
  availableOrder,
  boardFields,
  fieldSummary,
  hasUnreadFieldParams,
  hasUnreadFieldSort,
  parseFieldValues,
  rangesFromMemory,
  rangesMemory,
  staleOptions,
  unavailableFilterKeys,
  withRange,
  withValues,
  withoutKeys,
} from "./boardFieldFilters";
import { apiFilterQuery, filterQuery, filterSummary, parseFilters } from "./boardFilters";
import { MANUAL_ORDER, orderQuery, parseOrder } from "./boardSort";
import { fieldOf, projectFieldOf } from "./fieldTestSupport";

const LEVEL = fieldOf({
  key: "f_aaaa01",
  label: "Level",
  type: "single_select",
  settings: { options: [{ id: "o1", label: "High", colour: "red", order: 0 }] },
});
const DUE = fieldOf({ key: "f_aaaa04", label: "Due", type: "date" });
const CODE = fieldOf({ key: "f_aaaa07", label: "Code", type: "text" });
const AREA = projectFieldOf({ key: "f_aaaa09", label: "Area", type: "checkbox" });

test("AC4: the address keeps the values and the sort, in one canonical form", () => {
  const search = "?cf.f_aaaa01=o2&cf.f_aaaa01=o1&cf.f_aaaa01=o1&sort=cf.f_aaaa04&dir=desc";
  const filters = parseFilters(search);
  expect(filters.fieldValues).toEqual({ f_aaaa01: ["o1", "o2"] });
  expect(filterQuery(filters)).toBe("cf.f_aaaa01=o1&cf.f_aaaa01=o2");
  const order = parseOrder(search);
  expect(order).toEqual({ sort: "cf.f_aaaa04", dir: "desc" });
  expect(orderQuery(order)).toBe("sort=cf.f_aaaa04&dir=desc");
  // A round trip gives the same query
  expect(filterQuery(parseFilters(`?${filterQuery(filters)}`))).toBe(filterQuery(filters));
});

test("DEC-29.5: a range goes to the API, never to the address", () => {
  const filters = withRange(parseFilters(""), "f_aaaa04", { from: " 2026-01-01 ", to: "" });
  expect(filterQuery(filters)).toBe("");
  expect(apiFilterQuery(filters)).toBe("cf.f_aaaa04.from=2026-01-01");
  // A range in an address is never read
  expect(parseFilters("?cf.f_aaaa04.from=2026-01-01").fieldRanges).toBeUndefined();
});

test("AC5 adversarial: malformed names, keys, sorts and long values are not read", () => {
  const search = "?cf.F_AAAA01=x&cf.f_iiii01=x&cf.=x&cf.f_aaaa01=&cf.f_aaaa02=" + "x".repeat(41);
  expect(parseFieldValues(new URLSearchParams(search))).toEqual({});
  expect(hasUnreadFieldParams(search)).toBe(true);
  expect(hasUnreadFieldParams("?cf.f_aaaa01=o1&cf.f_aaaa01=o1&sort=title")).toBe(false);
  // Round 2: a `cf.` sort that the board does not read gives the manual order, and the board
  // knows that it dropped it, so it shows the sort notice
  for (const bad of ["?sort=cf.f_iiii01", "?sort=cf.F_AAAA01", "?sort=cf.", "?sort=cf.f_aaaa01&dir=sideways"]) {
    expect(parseOrder(bad)).toEqual(MANUAL_ORDER);
    expect(hasUnreadFieldSort(bad)).toBe(true);
  }
  expect(hasUnreadFieldSort("?sort=cf.f_aaaa01&dir=desc")).toBe(false);
  // A standard unknown sort keeps the silent manual order of packet 017
  expect(hasUnreadFieldSort("?sort=priority")).toBe(false);
});

test("Decision 13: the address gives at most 10 custom field filters", () => {
  const params = new URLSearchParams();
  for (let n = 0; n < 12; n += 1) {
    params.append(`cf.f_bbbb${String(n).padStart(2, "0")}`, "true");
  }
  expect(Object.keys(parseFieldValues(params))).toHaveLength(10);
});

test("AC-24 rule 7: a team board keeps organisation fields only, and no retired field", () => {
  const retired = fieldOf({ key: "f_aaaa05", state: "retired" });
  expect(boardFields([LEVEL, AREA, retired], "team")).toEqual([LEVEL]);
  expect(boardFields([LEVEL, AREA, retired], "project")).toEqual([LEVEL, AREA]);
});

test("AC5, AC-29 rule 3: unavailable filters and sorts leave", () => {
  let filters = withValues(parseFilters(""), "f_aaaa01", ["o1", "gone"]);
  filters = withValues(filters, "f_aaaa07", ["x"]); // text is not filterable
  filters = withValues(filters, "f_aaaa04", ["2026-01-01"]); // a date takes a range only
  filters = withRange(filters, "f_aaaa01", { from: "1", to: "" }); // a select takes no range
  expect(unavailableFilterKeys(filters, [LEVEL, DUE, CODE])).toEqual(["f_aaaa01", "f_aaaa04", "f_aaaa07"]);
  expect(staleOptions(filters, [LEVEL])).toEqual({ f_aaaa01: ["gone"] });
  expect(withoutKeys(filters, ["f_aaaa01"]).fieldValues).toEqual({ f_aaaa07: ["x"], f_aaaa04: ["2026-01-01"] });
  const sorted = { sort: "cf.f_aaaa07" as const, dir: "desc" as const };
  expect(availableOrder(sorted, [CODE])).toBe(sorted);
  expect(availableOrder(sorted, [LEVEL])).toEqual(MANUAL_ORDER);
  expect(availableOrder({ sort: "cf.f_aaaa04", dir: "asc" }, [fieldOf({ key: "f_aaaa04", type: "long_text" })])).toEqual(
    MANUAL_ORDER,
  );
});

test("KX-01: the summary names the fields, and only counts them while the fields are not loaded", () => {
  let filters = withValues(parseFilters(""), "f_aaaa01", ["o1", "gone"]);
  filters = withRange(filters, "f_aaaa04", { from: "", to: "2026-02-01" });
  expect(filterSummary(filters, null, null, null, { fields: [LEVEL, DUE], people: new Map() })).toBe(
    "Filters: Level is a removed option or High, Due up to 2026-02-01.",
  );
  expect(fieldSummary(filters, null, new Map())).toEqual(["2 custom field filters"]);
  const person = withValues(parseFilters(""), "f_aaaa06", ["0190d000-0000-7000-8000-00000000000a"]);
  const owner = fieldOf({ key: "f_aaaa06", label: "Owner", type: "person" });
  expect(fieldSummary(person, [owner], new Map())).toEqual(["Owner is 1 person"]);
});

test("DEC-29.5: the page memory of the ranges round trips and refuses a malformed entry", () => {
  const filters = withRange(parseFilters(""), "f_aaaa04", { from: "2026-01-01", to: "2026-01-31" });
  expect(rangesFromMemory(rangesMemory(filters))).toEqual({ f_aaaa04: { from: "2026-01-01", to: "2026-01-31" } });
  expect(rangesMemory(parseFilters(""))).toBe("");
  expect(rangesFromMemory("not json")).toEqual({});
  expect(rangesFromMemory('{"BAD":{"from":"1"},"f_aaaa05":{"from":5}}')).toEqual({});
});
