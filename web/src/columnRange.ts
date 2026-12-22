// Packet 017: a reload of the loaded range of one column (KX-04), and its messages. The server
// gives at most 200 cards for each request, so a long range comes back page by page. Review
// round 3: the board queue runs it, so it needs no guard against other requests.
import type { ApiResult, SessionEnd } from "./api";
import type { BoardColumn, ColumnPage, ColumnRequest } from "./boardApi";

export type ColumnFetch = (
  request: Pick<ColumnRequest, "cursor" | "limit">,
) => Promise<ApiResult<ColumnPage>>;

export type RangeResult =
  | { kind: "ok"; page: ColumnPage; items: BoardColumn["items"] }
  | { kind: "signed-out"; reason: SessionEnd }
  | { kind: "failed"; message: string; denied?: Denial; rejected?: true };

// Packet 029 round 5 (blocker 2): a 403 or 404 of a column read. The column read checks the same
// project access as the board read, so a live reload treats it as a board denial.
export type Denial = "forbidden" | "not-found";

// The result of a column reload, for a message. "silent": the user is signed out.
export type ReloadOutcome =
  | { kind: "ok" }
  | { kind: "failed"; message: string; denied?: Denial; rejected?: true }
  | { kind: "silent" };

const FIRST_PAGE = 50;
const MAX_PAGE = 200;
const ATTEMPTS = 2; // a column that changes between two pages is reloaded once more
const RELOADED = "The column is reloaded.";
const RELOAD_FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  forbidden: "You no longer have access to this board. Reload the page.",
  "not-found": "This project was not found. Reload the page.",
};
export const RELOAD_FAILED = "The column did not reload. Reload the page.";

type Attempt = RangeResult | { kind: "retry" };

// A first page of at least 50 cards, then the next pages until `loaded` cards are back or the
// column ends.
async function attempt(fetch: ColumnFetch, loaded: number): Promise<Attempt> {
  let request: Pick<ColumnRequest, "cursor" | "limit"> = {
    limit: Math.min(Math.max(loaded, FIRST_PAGE), MAX_PAGE),
  };
  let items: BoardColumn["items"] = [];
  for (;;) {
    const outcome = await fetch(request);
    if (outcome.kind === "signed-out") {
      return outcome;
    }
    if (outcome.kind === "conflict" && request.cursor !== undefined) {
      return { kind: "retry" };
    }
    if (outcome.kind !== "ok") {
      const message = RELOAD_FAILURES[outcome.kind] ?? RELOAD_FAILED;
      if (outcome.kind === "forbidden" || outcome.kind === "not-found") {
        return { kind: "failed", message, denied: outcome.kind };
      }
      if (outcome.kind === "invalid-reference") {
        // Packet 076 round 3: the filter names a value that the server refuses now. The caller
        // decides, so no retry sends the same filter again.
        return { kind: "failed", message, rejected: true };
      }
      return { kind: "failed", message };
    }
    items = [...items, ...outcome.data.items];
    const cursor = outcome.data.next_cursor;
    if (items.length >= loaded || cursor === null) {
      return { kind: "ok", page: outcome.data, items };
    }
    request = { cursor, limit: Math.min(loaded - items.length, MAX_PAGE) };
  }
}

export async function fetchRange(fetch: ColumnFetch, loaded: number): Promise<RangeResult> {
  for (let tries = 1; tries <= ATTEMPTS; tries++) {
    const result = await attempt(fetch, loaded);
    if (result.kind !== "retry") {
      return result;
    }
  }
  return { kind: "failed", message: RELOAD_FAILED };
}

// The reason of a failure, with the result of the reload after it.
export function withReload(reason: string, outcome: ReloadOutcome): string {
  if (outcome.kind === "ok") {
    return `${reason} ${RELOADED}`;
  }
  return outcome.kind === "failed" ? `${reason} ${outcome.message}` : reason;
}
