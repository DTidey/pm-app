// Packet 013, round 3: shared Vitest setup. A request that no stub handler answers fails the
// test, also when the production code catches the rejected fetch.
import { afterEach, expect } from "vitest";

import { takeUnexpectedRequests } from "./testSupport";

afterEach(() => {
  expect(takeUnexpectedRequests(), "requests without a stub handler").toEqual([]);
});
