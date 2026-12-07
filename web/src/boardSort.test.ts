// Packet 017 AC13 and AC15: the sort in the page address and the reorder neighbours.
import { expect, test } from "vitest";

import { MANUAL_ORDER, orderQuery, parseOrder } from "./boardSort";
import { actionPlacement, dropPlacement } from "./placement";
import { card } from "./testSupport";

test.each([
  ["", MANUAL_ORDER],
  ["?sort=title", { sort: "title", dir: "asc" }],
  ["?sort=title&dir=desc", { sort: "title", dir: "desc" }],
  ["?sort=task_id&dir=up", MANUAL_ORDER],
  ["?sort=bogus", MANUAL_ORDER],
  ["?sort=title&dir=", MANUAL_ORDER],
  ["?sort=state_entered_at&dir=desc", { sort: "state_entered_at", dir: "desc" }],
  ["?sort=updated_at&dir=asc", { sort: "updated_at", dir: "asc" }],
  ["?sort=manual&dir=desc", MANUAL_ORDER],
  ["?sort=evil", MANUAL_ORDER],
  ["?sort=toString", MANUAL_ORDER],
  ["?sort=constructor&dir=desc", MANUAL_ORDER],
  ["?sort=TITLE", MANUAL_ORDER],
])("parseOrder(%s)", (search, expected) => {
  expect(parseOrder(search)).toEqual(expected);
});

test("orderQuery leaves manual order out of the address", () => {
  expect(orderQuery(MANUAL_ORDER)).toBe("");
  expect(orderQuery({ sort: "title", dir: "desc" })).toBe("sort=title&dir=desc");
  expect(parseOrder(`?${orderQuery({ sort: "updated_at", dir: "desc" })}`)).toEqual({
    sort: "updated_at",
    dir: "desc",
  });
});

const items = [card(1, "todo"), card(2, "todo"), card(3, "todo")];

test("actionPlacement gives the neighbours in the shown order", () => {
  expect(actionPlacement(items, 0, "up")).toBeNull();
  expect(actionPlacement(items, 1, "up")).toEqual({ after_id: items[0].id });
  expect(actionPlacement(items, 2, "up")).toEqual({ before_id: items[0].id, after_id: items[1].id });
  expect(actionPlacement(items, 0, "down")).toEqual({ before_id: items[1].id, after_id: items[2].id });
  expect(actionPlacement(items, 1, "down")).toEqual({ before_id: items[2].id });
  expect(actionPlacement(items, 2, "down")).toBeNull();
  expect(actionPlacement(items, 1, "top")).toEqual({ to: "top" });
  expect(actionPlacement(items, 1, "bottom")).toEqual({ to: "bottom" });
});

test("dropPlacement puts the card at the place of the target card", () => {
  expect(dropPlacement(items, 2, 0)).toEqual({ after_id: items[0].id });
  expect(dropPlacement(items, 0, 1)).toEqual({ before_id: items[1].id, after_id: items[2].id });
  expect(dropPlacement(items, 0, 2)).toEqual({ before_id: items[2].id });
  expect(dropPlacement(items, 2, 1)).toEqual({ before_id: items[0].id, after_id: items[1].id });
  expect(dropPlacement(items, 1, 1)).toBeNull();
  expect(dropPlacement(items, -1, 1)).toBeNull();
});
