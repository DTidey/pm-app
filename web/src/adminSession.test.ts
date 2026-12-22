// Packet 018 (AC13): the request gate and the combined answer.
import { afterEach, expect, test, vi } from "vitest";

import type { ApiResult } from "./api";
import { listUsers } from "./adminApi";
import { adminRequest, firstFailure, registerAdminGate } from "./adminSession";
import { deferred, json, stubApi, testGate } from "./testSupport";

const OK: ApiResult<number> = { kind: "ok", data: 1 };
const SIGNED_OUT: ApiResult<number> = { kind: "signed-out", reason: "unauthenticated" };
const FORBIDDEN: ApiResult<number> = { kind: "forbidden" };
const NOT_FOUND: ApiResult<number> = { kind: "not-found" };
const FAILED: ApiResult<number> = { kind: "failed" };

afterEach(() => {
  vi.unstubAllGlobals();
});

test.each([
  ["all ok", [OK, OK, OK], null],
  ["404, 404, 403: the 403 wins", [NOT_FOUND, NOT_FOUND, FORBIDDEN], FORBIDDEN],
  ["404, 403, 401: the 401 wins", [NOT_FOUND, FORBIDDEN, SIGNED_OUT], SIGNED_OUT],
  ["403, 401: the 401 wins in any position", [FORBIDDEN, SIGNED_OUT, OK], SIGNED_OUT],
  ["failed, 404: the first other failure", [OK, FAILED, NOT_FOUND], FAILED],
])("firstFailure: %s", (_name, results, expected) => {
  expect(firstFailure(results)).toEqual(expected);
});

// Round 5: while the admin screens are closed, the gate sends nothing and reports nothing.
test("adminRequest refuses to send while the gate is closed", async () => {
  const fetchMock = stubApi({});
  testGate.open = false;
  expect(await listUsers("user")).toEqual({ kind: "forbidden" });
  expect(await adminRequest("/api/v1/teams", { interaction: "user", method: "POST" })).toEqual({
    kind: "forbidden",
  });
  expect(fetchMock).not.toHaveBeenCalled();
  expect(testGate.lost).not.toHaveBeenCalled();
});

// Round 5: without a registered App, the gate is closed (fail closed).
test("without a registered gate, no admin request goes out", async () => {
  const fetchMock = stubApi({});
  const restore = registerAdminGate({
    open: () => false,
    capture: () => ({ lost: vi.fn(), signedOut: vi.fn() }),
  });
  expect((await listUsers("user")).kind).toBe("forbidden");
  restore();
  expect(fetchMock).not.toHaveBeenCalled();
});

test.each([
  [403, 1, 0],
  [401, 0, 1],
  [404, 0, 0],
  [200, 0, 0],
])("adminRequest reports answer %i at once", async (status, lost, signedOut) => {
  stubApi({ "GET /x": () => json(status === 200 ? {} : { type: "x" }, status) });
  await adminRequest("/x", { interaction: "background" });
  expect(testGate.lost).toHaveBeenCalledTimes(lost);
  expect(testGate.signedOut).toHaveBeenCalledTimes(signedOut);
});

// Round 5: the report comes with the answer, before the caller sees the result.
test("adminRequest reports a 403 before the caller continues", async () => {
  const pending = deferred();
  stubApi({ "GET /x": () => pending.promise });
  const order: string[] = [];
  testGate.lost.mockImplementation(() => order.push("reported"));
  const request = adminRequest("/x", { interaction: "background" }).then(() => order.push("caller"));
  pending.resolve(json({ type: "forbidden" }, 403));
  await request;
  expect(order).toEqual(["reported", "caller"]);
});
