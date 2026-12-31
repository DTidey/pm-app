// Packet 165 (spec 147 sections d and j, I4-11): one write of the access section and its answer.
// A write runs once at a time. A refusal keeps the open dialog and names the cause:
// - 409 `revision_conflict` (CON-01): the project changed. The page reads it again, and the user
//   can save again on the new revision.
// - 409 `grant_exists` or `team_retired`, 422 `invalid_reference` or `owner_unchanged`.
// - 403 or 404: the user lost the access management. The page reads the project again.
// - 503 `write_conflict_retry` (DEC-62.15): nothing changed, and the same write can succeed later.
// An answer that comes after the section closed (an access loss purges the page) shows nothing.
import { useEffect, useRef, useState } from "react";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import type { ProjectDetail } from "./projectsApi";

export const CONFLICT_MESSAGE = "The project changed while you worked. The current values are shown. Try again.";
export const RETRY_MESSAGE = "The server was busy, and nothing changed. Try again.";
export const DENIED_MESSAGE = "You cannot manage the access of this project.";

export interface WriteContext {
  csrfToken: string;
  // A saved change: the page shows `saved` (a manager view of the answer, or null), then reads
  // the project again in the session of the write.
  onChanged: (session: SessionHandle | null, saved: ProjectDetail | null) => void;
  // A refusal that can mean the project changed: the page reads it again.
  onStale: () => void;
  onSignedOut: OnSignedOut;
}

function conflictText(problem: string | null): string {
  if (problem === "grant_exists") {
    return "This user or team already has a grant.";
  }
  if (problem === "team_retired") {
    return "The team is retired. Choose another team.";
  }
  return CONFLICT_MESSAGE;
}

// The message of a refusal, and whether the page reads the project again.
export function refusalOf(result: ApiResult<unknown>, owner: boolean): { text: string; stale: boolean } {
  switch (result.kind) {
    case "conflict":
      return { text: conflictText(result.problem), stale: result.problem === "revision_conflict" };
    case "invalid-reference":
      return {
        text: owner
          ? "This user cannot be the owner. Choose an enabled Contributor or administrator."
          : "This user or team is not available. Search again.",
        stale: false,
      };
    case "owner-unchanged":
      return { text: "This user is already the owner.", stale: true };
    case "forbidden":
    case "not-found":
      return { text: DENIED_MESSAGE, stale: true };
    case "invalid":
      return { text: "Check the values and try again.", stale: false };
    case "failed":
      return { text: result.retry ? RETRY_MESSAGE : "The change failed. Try again.", stale: false };
    default:
      return { text: "The change failed. Try again.", stale: false };
  }
}

export function useAccessWrite(context: WriteContext) {
  const [pending, setPending] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const pendingRef = useRef(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  // Returns true when the write saved. `owner` names the refusal texts of an owner transfer.
  // `toView` reads the manager view of an ok answer, when the route answers with one.
  const run = async <T>(
    call: (csrfToken: string) => Promise<ApiResult<T>>,
    owner = false,
    toView: (data: T) => ProjectDetail | null = () => null,
  ): Promise<boolean> => {
    if (pendingRef.current) {
      return false;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors([]);
    const session = currentSession();
    const result = await call(context.csrfToken);
    pendingRef.current = false;
    if (!mounted.current) {
      return false;
    }
    setPending(false);
    if (result.kind === "ok") {
      context.onChanged(session, toView(result.data));
      return true;
    }
    if (result.kind === "signed-out") {
      context.onSignedOut(result.reason);
      return false;
    }
    const refusal = refusalOf(result, owner);
    setErrors([refusal.text]);
    if (refusal.stale) {
      context.onStale();
    }
    return false;
  };
  return { pending, errors, clear: () => setErrors([]), run };
}
