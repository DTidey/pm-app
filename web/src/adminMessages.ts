// Packet 018: the message of each failed administration write, for an element with role="alert".
import type { ApiResult } from "./api";

// The 409 problem types of packet 018 (ARCHITECTURE.md 10.2 errors).
const CONFLICTS: Record<string, string> = {
  last_administrator: "At least one enabled service administrator must remain.",
  team_name_taken: "A team with this name exists.",
  team_retired: "The team is retired.",
  team_has_outstanding_work: "The team has open tasks. Finish them before you retire the team.",
  membership_exists: "This person is already a member of the team.",
};

export function conflictMessage(problem: string | null): string {
  return (problem !== null && CONFLICTS[problem]) || "The data changed. Check the list and try again.";
}

// A 401 ends the session elsewhere (onSignedOut), so it has no message here.
export function failureMessage<T>(result: Exclude<ApiResult<T>, { kind: "ok" }>): string {
  switch (result.kind) {
    case "forbidden":
      return "Only a service administrator can do this.";
    case "not-found":
      return "The record was not found. Check the list and try again.";
    case "conflict":
      return conflictMessage(result.problem);
    case "invalid-reference":
      return "This person cannot be added. Only enabled users can join a team.";
    case "invalid":
      return result.items.map((item) => item.msg).join(" ") || "The value is not valid.";
    case "signed-out":
      return "";
    default:
      return "The request failed. Try again.";
  }
}
