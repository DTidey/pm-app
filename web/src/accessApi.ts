// Packet 165 (spec 147 section d, I4-11): the requests of the access section of the project page.
// The grant routes, the visibility change and the candidate reads of packet 158, and the owner
// transfer of packet 165. Every write is a user action (SES-01 item 3). The visibility change and
// the owner transfer send `If-Match` with the revision of the read. Only the owner and
// administrators get an answer other than 403 or 404 (AC-12).
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { Visibility } from "./labels";
import type { ProjectDetail } from "./projectsApi";

export type GranteeKind = "user" | "team";

export interface GrantView {
  id: string;
  grantee_type: GranteeKind;
  grantee: { id: string; name: string };
}

// A candidate holds the ID and the name only. 20 to a page, no total.
export interface Candidate {
  id: string;
  name: string;
}

export interface CandidatePage {
  items: Candidate[];
  next_cursor: string | null;
}

function base(projectId: string): string {
  return `/api/v1/projects/${encodeURIComponent(projectId)}`;
}

export function addGrant(
  projectId: string,
  kind: GranteeKind,
  granteeId: string,
  csrfToken: string,
): Promise<ApiResult<GrantView>> {
  const body = kind === "user" ? { user_id: granteeId } : { team_id: granteeId };
  return requestJson<GrantView>(`${base(projectId)}/grants`, { interaction: "user", method: "POST", csrfToken, body });
}

export function removeGrant(projectId: string, grantId: string, csrfToken: string): Promise<ApiResult<undefined>> {
  return requestJson<undefined>(`${base(projectId)}/grants/${encodeURIComponent(grantId)}`, {
    interaction: "user",
    method: "DELETE",
    csrfToken,
  });
}

export function setVisibility(
  projectId: string,
  revision: number,
  visibility: Visibility,
  csrfToken: string,
): Promise<ApiResult<ProjectDetail>> {
  return requestJson<ProjectDetail>(`${base(projectId)}/visibility`, {
    interaction: "user",
    method: "PUT",
    csrfToken,
    ifMatch: revision,
    body: { visibility },
  });
}

// The answer is 204: after the transfer the former owner reads no manager view, and possibly not
// the project. The page reads the project again.
export function transferOwner(
  projectId: string,
  revision: number,
  userId: string,
  csrfToken: string,
): Promise<ApiResult<undefined>> {
  return requestJson<undefined>(`${base(projectId)}/owner`, {
    interaction: "user",
    method: "PUT",
    csrfToken,
    ifMatch: revision,
    body: { user_id: userId },
  });
}

function query(text: string, cursor: string | null, first: string[] = []): string {
  const parts = [...first];
  if (text.trim() !== "") {
    parts.push(`q=${encodeURIComponent(text.trim())}`);
  }
  if (cursor !== null) {
    parts.push(`cursor=${encodeURIComponent(cursor)}`);
  }
  return parts.length === 0 ? "" : `?${parts.join("&")}`;
}

// `kind` chooses the grant candidates: enabled users or teams that are not retired. `owner`
// chooses the owner candidates: enabled Contributors and administrators, without the owner.
export function searchCandidates(
  projectId: string,
  kind: GranteeKind | "owner",
  text: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<CandidatePage>> {
  let path: string;
  try {
    path =
      kind === "owner"
        ? `${base(projectId)}/owner-candidates${query(text, cursor)}`
        : `${base(projectId)}/grant-candidates${query(text, cursor, [`kind=${kind}`])}`;
  } catch {
    return Promise.resolve({ kind: "failed" });
  }
  return requestJson<CandidatePage>(path, { interaction });
}
