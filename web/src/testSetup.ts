// Packet 013, round 3: shared Vitest setup. A request that no stub handler answers fails the
// test, also when the production code catches the rejected fetch.
// Packet 018, round 5: every test starts with the open test gate of testSupport.
// Packet 051 (DEC-48): every test starts with the session token of CONTRIBUTOR, as after an
// applied /me answer. A test of the App or of the token rule sets its own.
// Packet 029: every test gets an inert WebSocket that never opens, so the live client of the app
// sends nothing and no test opens a real socket. The live tests give their own fake socket.
import { afterEach, beforeEach, expect } from "vitest";

import { registerAdminGate } from "./adminSession";
import { setSessionToken } from "./api";
import { InertSocket } from "./liveTestSupport";
import { CONTRIBUTOR, takeUnexpectedRequests, testGate } from "./testSupport";

globalThis.WebSocket = InertSocket as unknown as typeof WebSocket;

let restoreGate: () => void = () => undefined;

// Packet 064, round 2: every ul and ol that a test renders keeps its list role in Safari. It has
// role="list" (no markers on purpose), or it has no class, so the base rule of styles/index.css
// gives it markers. tests/test_design_tokens.py checks that rule.
const unmarkedLists: string[] = [];
// The script tests run in Node, with no DOM and no MutationObserver.
const listWatch =
  typeof MutationObserver === "undefined" ? null : new MutationObserver((records) => checkLists(records));

function checkLists(records: MutationRecord[]) {
  for (const record of records) {
    for (const node of record.addedNodes) {
      if (!(node instanceof Element)) {
        continue;
      }
      const lists = [...(node.matches("ul, ol") ? [node] : []), ...node.querySelectorAll("ul, ol")];
      for (const list of lists) {
        if (list.getAttribute("role") !== "list" && list.getAttribute("class") !== null) {
          unmarkedLists.push(`${list.tagName.toLowerCase()} class="${list.getAttribute("class") ?? ""}"`);
        }
      }
    }
  }
}

beforeEach(() => {
  unmarkedLists.length = 0;
  listWatch?.observe(document.body, { childList: true, subtree: true });
  setSessionToken(CONTRIBUTOR.csrf_token);
  testGate.lost.mockReset();
  testGate.signedOut.mockReset();
  testGate.open = true;
  restoreGate = registerAdminGate({
    open: () => testGate.open,
    capture: () => ({ lost: testGate.lost, signedOut: testGate.signedOut }),
  });
});

afterEach(() => {
  checkLists(listWatch?.takeRecords() ?? []);
  listWatch?.disconnect();
  expect(unmarkedLists, "lists without role=list or markers").toEqual([]);
  restoreGate();
  setSessionToken(null);
  expect(takeUnexpectedRequests(), "requests without a stub handler").toEqual([]);
});
