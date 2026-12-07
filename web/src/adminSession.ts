// Packet 018, round 3 (AC13): the one rule for every answer of an administration request.
// A 401 ends the session on screen. A 403 means the user is no longer an administrator, so the
// App re-reads /me, which ends the admin screens. Every admin request site goes through here.
import { useEffect } from "react";

import type { ApiResult } from "./api";

export interface SessionHandlers {
  onSignedOut: () => void;
  onSessionChanged: () => void;
}

export type Failure = Exclude<ApiResult<never>, { kind: "ok" }>;

// Calls the matching handler. True when the answer ended or changed the session.
export function reportSession<T>(result: ApiResult<T>, handlers: SessionHandlers): boolean {
  if (result.kind === "signed-out") {
    handlers.onSignedOut();
    return true;
  }
  if (result.kind === "forbidden") {
    handlers.onSessionChanged();
    return true;
  }
  return false;
}

// The answer of several requests made together: a 401 first, then a 403, then the first other
// failure. A 404 on one request never hides a 401 or a 403 on another. Null when all are ok.
export function firstFailure(results: ApiResult<unknown>[]): Failure | null {
  const failures = results.filter((result): result is Failure => result.kind !== "ok");
  return (
    failures.find((result) => result.kind === "signed-out") ??
    failures.find((result) => result.kind === "forbidden") ??
    failures[0] ??
    null
  );
}

// For a load through useApiData: useApiData already calls onSignedOut on a 401, so this hook
// handles the 403 half of reportSession().
export function useRefreshOnForbidden<T>(
  result: ApiResult<T> | null,
  onSessionChanged: () => void,
): void {
  useEffect(() => {
    if (result?.kind === "forbidden") {
      onSessionChanged();
    }
  }, [result, onSessionChanged]);
}
