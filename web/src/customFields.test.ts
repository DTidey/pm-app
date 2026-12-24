// Packet 100 round 2 (01 section 12.1, CF-11, AT-55): no typed value changes silently. A number
// draft becomes a JSON number only when it is a plain decimal that a double holds exactly. Any
// other text goes as typed, so the server refuses it and names the field.
import { expect, test } from "vitest";

import { draftOf, numberOf, valueOf } from "./customFields";

const NUMBER = { key: "f_num001", label: "Points", type: "number", settings: {} };

test.each([
  ["0x10", "hex"],
  ["0b11", "binary"],
  ["0o7", "octal"],
  ["0.12345678901234567", "a long decimal that a double rounds"],
  ["1234567890123456789", "a long whole number that a double rounds"],
  [" 12", "a leading space"],
  ["1,5", "a decimal comma"],
  ["Infinity", "infinity"],
  ["1e999", "an exponent beyond a double"],
  [".5", "no whole part"],
  ["-999999999999999.9", "16 significant digits"],
])("AT-55: %s (%s) goes as typed", (typed) => {
  expect(numberOf(typed)).toBe(typed);
  expect(valueOf(NUMBER, typed)).toBe(typed);
});

test.each([
  ["12", 12],
  ["-3.25", -3.25],
  ["2.50", 2.5],
  ["1000000000000000", 1e15],
  ["-99999999999999.9", -99999999999999.9],
  ["0.000001", 0.000001],
  ["1e3", 1000],
])("AT-55: %s becomes the number %s", (typed, expected) => {
  expect(valueOf(NUMBER, typed)).toBe(expected);
});

// Every other type sends the draft as typed. An empty draft clears the key.
test("text, date and URL drafts go as typed, and an empty draft clears", () => {
  for (const type of ["text", "long_text", "url", "date"]) {
    const field = { key: "f_txt001", label: "Value", type, settings: {} };
    expect(valueOf(field, " 0x10 ")).toBe(" 0x10 ");
    expect(valueOf(field, "")).toBeNull();
  }
  expect(valueOf(NUMBER, "")).toBeNull();
  expect(draftOf(NUMBER, 2.5)).toBe("2.5");
});
