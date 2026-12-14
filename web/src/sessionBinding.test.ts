// Packet 051 round 2 (finding 1): a multi-request operation belongs to the session of its start.
// After an account change (the tab applies the token of B), no later page goes out with the token
// of B, and the operation gets a failure. The same token again changes nothing.
import { afterEach, expect, test } from "vitest";

import { listUsers } from "./adminApi";
import { setSessionToken } from "./api";
import { listEligiblePeople } from "./boardApi";
import { getCandidates } from "./taskApi";
import { type Handler, PROJECT_ID, callsTo, deferred, headersOf, json, stubApi } from "./testSupport";

const PEOPLE = `GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`;
const TASK = "0190c000-0000-7000-8000-000000000001";
const CANDIDATES = `GET /api/v1/tasks/${TASK}/assignee-candidates?limit=200`;
const USERS = "GET /api/v1/users?limit=200";

function page(name: string, next_cursor: string | null) {
  return json({ items: [{ id: `id-${name}`, name }], total: 2, next_cursor });
}

// An account switch as the App does it: the token goes when the purge starts, and the token of
// the new user applies after it.
function switchAccount() {
  setSessionToken(null);
  setSessionToken("csrf-b");
}

afterEach(() => {
  setSessionToken(null);
});

type Operation = () => Promise<unknown>;
const OPERATIONS: [string, string, (more: string) => string, Operation][] = [
  ["listEligiblePeople", PEOPLE, (c) => `${PEOPLE}&cursor=${c}`, () => listEligiblePeople(PROJECT_ID, "user")],
  [
    "getCandidates",
    CANDIDATES,
    (c) => `GET /api/v1/tasks/${TASK}/assignee-candidates?limit=200&cursor=${c}`,
    () => getCandidates(TASK, "user", (call) => call()),
  ],
  ["listUsers", USERS, (c) => `${USERS}&cursor=${c}`, () => listUsers("user")],
];

// Finding 1: page 1 is held across the switch. No page-2 request goes out, with any token.
test.each(OPERATIONS)("%s sends no later page after an account switch", async (_name, first, next, run) => {
  const held = deferred();
  const handlers: Record<string, Handler> = { [first]: () => held.promise, [next("c2")]: () => page("Bob", null) };
  const mock = stubApi(handlers);
  const result = run();
  switchAccount();
  held.resolve(page("Ada", "c2"));
  expect(await result).toEqual({ kind: "failed" });
  expect(callsTo(mock, next("c2"))).toHaveLength(0);
  expect(headersOf(callsTo(mock, first)[0])["X-PM-CSRF-Token"]).toBe("csrf-abc");
});

// The control: a /me answer with the same token keeps the session, so page 2 goes out with it.
test.each(OPERATIONS)("%s reads every page while the session stays", async (_name, first, next, run) => {
  const held = deferred();
  const mock = stubApi({ [first]: () => held.promise, [next("c2")]: () => page("Bob", null) });
  const result = run();
  setSessionToken("csrf-abc");
  held.resolve(page("Ada", "c2"));
  const answer = (await result) as { kind: string; data: { name: string }[] };
  expect(answer.kind).toBe("ok");
  expect(answer.data.map((person) => person.name)).toEqual(["Ada", "Bob"]);
  expect(headersOf(callsTo(mock, next("c2"))[0])["X-PM-CSRF-Token"]).toBe("csrf-abc");
});
