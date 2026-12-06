// Packet 013 AC7, round 2: KX-05 shows the exact UTC cutoff. No rounding, no lost fraction.
import { expect, test } from "vitest";

import { exactUtc } from "./DoneWindowNote";

test.each([
  ["2026-11-06T09:30:15.123456Z", "2026-11-06 09:30:15.123456 UTC"],
  ["2026-11-06T09:30:15.123456+00:00", "2026-11-06 09:30:15.123456 UTC"],
  ["2026-11-06T09:30:15Z", "2026-11-06 09:30:15 UTC"],
  ["2026-11-06T09:30:15+00:00", "2026-11-06 09:30:15 UTC"],
  ["2026-11-06T09:30:59.999999Z", "2026-11-06 09:30:59.999999 UTC"],
  ["2026-11-06T09:30:00.5Z", "2026-11-06 09:30:00.5 UTC"],
  // Adversarial: another offset converts to UTC and keeps the fraction digits.
  ["2026-11-06T10:30:15.000001+01:00", "2026-11-06 09:30:15.000001 UTC"],
  ["2026-01-01T00:30:15.25-01:00", "2026-01-01 01:30:15.25 UTC"],
])("%s shows as %s", (value, shown) => {
  expect(exactUtc(value)).toBe(shown);
});

test.each([
  "not a date",
  "",
  "2026-11-06T09:30:15",
  "2026-11-06 09:30:15Z",
  "2026-13-45T99:99:99Z",
  // Round 3: offsets that match the pattern but are not valid. Formatting must not throw.
  "2026-11-06T09:30:15+25:00",
  "2026-11-06T09:30:15-24:00",
  "2026-11-06T09:30:15.5+05:60",
])(
  "an unparseable value %j shows unchanged",
  (value) => {
    expect(exactUtc(value)).toBe(value);
  },
);
