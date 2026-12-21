// Packet 018 (AC13): the one rule for the administration screens and their requests.
//
// Round 4: `adminAvailable()` is the one source of truth for "the admin screens are available".
// Round 5: `adminRequest()` is the one way to send an admin request. It refuses to send while the
// screens are closed, and it reports a 401 or a 403 the moment that answer arrives: before any
// combining of answers, before any stale-answer check and before any screen sees the answer.
import { type OnSignedOut, type ApiResult, type Me, type RequestOptions, requestJson } from "./api";

// "checking": an admin request answered 401 or 403, or the user changed their own role or
// suspension, and no /me read has answered since. "failed": that /me read failed. Only a /me
// answer that arrives after the loss sets "ok" again. Until then the screens stay closed.
export type AdminCheck = "ok" | "checking" | "failed";

export function adminAvailable(me: Me, check: AdminCheck): boolean {
  return check === "ok" && me.role === "service_administrator";
}

// Where a request reports its 401 or 403. The App binds both to the session that sent it.
export interface AdminReport {
  lost: () => void;
  signedOut: OnSignedOut;
}

// The App registers the gate. `open()` is true only while the admin screens are available.
export interface AdminGate {
  open: () => boolean;
  capture: () => AdminReport;
}

// Without a registered App, no admin request goes out (fail closed).
const CLOSED: AdminGate = {
  open: () => false,
  capture: () => ({ lost: () => undefined, signedOut: () => undefined }),
};
let gate: AdminGate = CLOSED;

// Returns the function that restores the gate before this one.
export function registerAdminGate(next: AdminGate): () => void {
  const previous = gate;
  gate = next;
  return () => {
    if (gate === next) {
      gate = previous;
    }
  };
}

// The answer of a request that the gate refused. Nothing went out, so nothing is reported.
export const REFUSED: ApiResult<never> = { kind: "forbidden" };

export async function adminRequest<T>(
  path: string,
  options: RequestOptions,
): Promise<ApiResult<T>> {
  const current = gate;
  if (!current.open()) {
    return REFUSED;
  }
  const report = current.capture();
  const result = await requestJson<T>(path, options);
  if (result.kind === "signed-out") {
    report.signedOut(result.reason);
  } else if (result.kind === "forbidden") {
    report.lost();
  }
  return result;
}

export type Failure = Exclude<ApiResult<never>, { kind: "ok" }>;

// The answer of several requests made together, for the data only: a 401 first, then a 403,
// then the first other failure. Null when all are ok. Each request has already reported its
// own 401 or 403 through adminRequest().
export function firstFailure(results: ApiResult<unknown>[]): Failure | null {
  const failures = results.filter((result): result is Failure => result.kind !== "ok");
  return (
    failures.find((result) => result.kind === "signed-out") ??
    failures.find((result) => result.kind === "forbidden") ??
    failures[0] ??
    null
  );
}
