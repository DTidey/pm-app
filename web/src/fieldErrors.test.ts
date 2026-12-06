// Packet 013 AC5: 422 detail items go to their fields. Other items are form-level.
import { expect, test } from "vitest";

import { FORM_LEVEL, fieldErrors } from "./fieldErrors";

test("a body field item goes to its field, other items to the form", () => {
  const errors = fieldErrors(
    [
      { loc: ["body", "name"], msg: "Value error, must not be blank" },
      { loc: ["body", "name"], msg: "String should have at most 200 characters" },
      { loc: ["body"], msg: "Value error, target_date must not be before start_date" },
      { loc: ["body", "owner_id"], msg: "Extra inputs are not permitted" },
      { loc: ["query", "limit"], msg: "Input should be less than or equal to 200" },
    ],
    ["name", "description"],
  );
  expect(errors).toEqual({
    name: ["must not be blank", "String should have at most 200 characters"],
    [FORM_LEVEL]: [
      "target_date must not be before start_date",
      "Extra inputs are not permitted",
      "Input should be less than or equal to 200",
    ],
  });
});

test("no items give no errors", () => {
  expect(fieldErrors([], ["name"])).toEqual({});
});

// Generalising check (round 3): a malformed 422 item must not throw in the submit handler.
test("an item without loc or msg is a form-level message", () => {
  const items = [{ msg: "Odd" }, { loc: ["body", "name"] }] as never;
  expect(fieldErrors(items, ["name"])).toEqual({
    [FORM_LEVEL]: ["Odd"],
    name: ["The value is not valid."],
  });
});
