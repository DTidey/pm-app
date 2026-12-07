// Packet 013, round 3: shared Vitest setup. A request that no stub handler answers fails the
// test, also when the production code catches the rejected fetch.
// Packet 018, round 5: every test starts with the open test gate of testSupport.
import { afterEach, beforeEach, expect } from "vitest";

import { registerAdminGate } from "./adminSession";
import { takeUnexpectedRequests, testGate } from "./testSupport";

let restoreGate: () => void = () => undefined;

beforeEach(() => {
  testGate.lost.mockReset();
  testGate.signedOut.mockReset();
  testGate.open = true;
  restoreGate = registerAdminGate({
    open: () => testGate.open,
    capture: () => ({ lost: testGate.lost, signedOut: testGate.signedOut }),
  });
});

afterEach(() => {
  restoreGate();
  expect(takeUnexpectedRequests(), "requests without a stub handler").toEqual([]);
});
