// Packet 018 round 3 (AC13): the shared rule for 401 and 403, and the combined answer.
import { expect, test, vi } from "vitest";

import type { ApiResult } from "./api";
import { firstFailure, reportSession } from "./adminSession";

const OK: ApiResult<number> = { kind: "ok", data: 1 };
const SIGNED_OUT: ApiResult<number> = { kind: "signed-out" };
const FORBIDDEN: ApiResult<number> = { kind: "forbidden" };
const NOT_FOUND: ApiResult<number> = { kind: "not-found" };
const FAILED: ApiResult<number> = { kind: "failed" };

test.each([
  ["all ok", [OK, OK, OK], null],
  ["404, 404, 403: the 403 wins", [NOT_FOUND, NOT_FOUND, FORBIDDEN], FORBIDDEN],
  ["404, 403, 401: the 401 wins", [NOT_FOUND, FORBIDDEN, SIGNED_OUT], SIGNED_OUT],
  ["403, 401: the 401 wins in any position", [FORBIDDEN, SIGNED_OUT, OK], SIGNED_OUT],
  ["failed, 404: the first other failure", [OK, FAILED, NOT_FOUND], FAILED],
])("firstFailure: %s", (_name, results, expected) => {
  expect(firstFailure(results)).toEqual(expected);
});

test.each([
  [SIGNED_OUT, 1, 0, true],
  [FORBIDDEN, 0, 1, true],
  [NOT_FOUND, 0, 0, false],
  [OK, 0, 0, false],
])("reportSession(%j)", (result, signedOut, changed, reported) => {
  const handlers = { onSignedOut: vi.fn(), onSessionChanged: vi.fn() };
  expect(reportSession(result, handlers)).toBe(reported);
  expect(handlers.onSignedOut).toHaveBeenCalledTimes(signedOut);
  expect(handlers.onSessionChanged).toHaveBeenCalledTimes(changed);
});
