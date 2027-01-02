// Packet 100 (CF-16, AC-26 rules 8 and 9): the people search of a person field, the route of
// packets 094 and 102. The request names the field and the record: a task, the project of a new
// task, or a new operational task. The server checks the edit authority for that field on that
// record. Each result holds the user ID, the name and the team names only, 20 to a page, and
// enabled users only (CF-08).
import { type ApiResult, type Interaction, requestJson } from "./api";

// Packet 168 (AC-26 rule 8): `projectRecordId` is the project record itself, `riskIssueId` a
// published risk/issue. Packet 172: `newProject` is a new project, `newRiskIssueIn` a new
// risk/issue of that project (packet 163 routes).
export type PickerRecord =
  | { taskId: string }
  | { projectId: string }
  | { operational: true }
  | { projectRecordId: string }
  | { riskIssueId: string }
  | { newProject: true }
  | { newRiskIssueIn: string };

export interface PersonCandidate {
  id: string;
  name: string;
  teams: string[];
}

export interface PeoplePage {
  items: PersonCandidate[];
  next_cursor: string | null;
}

function recordQuery(record: PickerRecord): string {
  if ("taskId" in record) {
    return `task_id=${encodeURIComponent(record.taskId)}`;
  }
  if ("projectId" in record) {
    return `record_type=task&project_id=${encodeURIComponent(record.projectId)}`;
  }
  if ("projectRecordId" in record) {
    return `project_id=${encodeURIComponent(record.projectRecordId)}`;
  }
  if ("riskIssueId" in record) {
    return `risk_issue_id=${encodeURIComponent(record.riskIssueId)}`;
  }
  if ("newProject" in record) {
    return "record_type=project";
  }
  if ("newRiskIssueIn" in record) {
    return `record_type=risk_issue&project_id=${encodeURIComponent(record.newRiskIssueIn)}`;
  }
  return "record_type=task";
}

// A text or an ID that `encodeURIComponent` cannot encode is a failure, not an exception.
export function searchPeople(
  fieldId: string,
  record: PickerRecord,
  text: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<PeoplePage>> {
  let path: string;
  try {
    path = `/api/v1/people?field_id=${encodeURIComponent(fieldId)}&${recordQuery(record)}`;
    if (text.trim() !== "") {
      path += `&q=${encodeURIComponent(text.trim())}`;
    }
    if (cursor !== null) {
      path += `&cursor=${encodeURIComponent(cursor)}`;
    }
  } catch {
    return Promise.resolve({ kind: "failed" });
  }
  return requestJson<PeoplePage>(path, { interaction });
}
