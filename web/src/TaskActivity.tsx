// Packet 019: the task activity of the task page, newest first (ACT-01, KX-07). Each entry names
// the actor, the server time and the change. It never shows old text. A team or a project that the
// reader cannot read now shows as "a team you cannot see".
import { Button } from "@/components/ui/button";

import type { ApiResult } from "./api";
import { WORKFLOW_LABELS } from "./labels";
import {
  type ActivityEntry,
  type Page,
  type ProjectLabel,
  type TeamLabel,
  type ValueItem,
  personName,
} from "./taskApi";

function teamName(team: TeamLabel): string {
  return team.name ?? "a team you cannot see";
}

function projectText(project: ProjectLabel | null): string {
  if (project === null) {
    return "Operational";
  }
  return project.name === null ? "a project you cannot see" : `${project.name} (${project.display_id})`;
}

const FIELD_NAMES = { title: "the title", description: "the description" };

// Packet 086 (CF-12): a value as plain text (CF-11: never HTML). Null is empty.
function valueText(value: unknown): string {
  if (value === null || value === undefined) {
    return "empty";
  }
  if (Array.isArray(value)) {
    return value.map(valueText).join(", ");
  }
  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }
  return typeof value === "string" ? value : JSON.stringify(value);
}

function valueChange(item: ValueItem): string {
  return item.values_shown ? `${item.label} from ${valueText(item.before)} to ${valueText(item.after)}` : item.label;
}

export function describe(entry: ActivityEntry): string {
  switch (entry.action) {
    case "task.created":
      return `Created the task in ${WORKFLOW_LABELS[entry.state]}. Team: ${teamName(entry.team)}. Project: ${projectText(entry.project)}.`;
    case "task.workflow_changed":
      return `Moved the task from ${WORKFLOW_LABELS[entry.from_state]} to ${WORKFLOW_LABELS[entry.to_state]}.`;
    case "task.edited":
      return `Changed ${entry.fields.map((field) => FIELD_NAMES[field]).join(" and ")}.`;
    case "task.team_changed":
      return `Changed the responsible team from ${teamName(entry.from_team)} to ${teamName(entry.to_team)}.`;
    case "task.project_changed":
      return `Changed the project from ${projectText(entry.from_project)} to ${projectText(entry.to_project)}.`;
    case "task.assignee_added":
      return `Added ${personName(entry.assignee)} as an assignee.`;
    case "task.assignee_removed":
      return `Removed ${personName(entry.assignee)} as an assignee.`;
    case "task.assignee_replaced":
      return `Replaced ${personName(entry.removed_assignee)} with ${personName(entry.added_assignee)} as an assignee.`;
    case "task.comment_added":
      return "Added a comment.";
    case "task.archived": // packet 157 (ACT-01)
      return "Archived the task.";
    case "task.restored":
      return "Restored the task.";
    case "task.custom_values_changed":
      return entry.changes.length === 0 ? "Changed custom fields." : `Changed ${entry.changes.map(valueChange).join("; ")}.`;
    case "task.custom_values_removed":
      return `Removed the values of the fields of ${projectText(entry.project)}.`;
  }
}

// The server time in UTC, to the minute. A value that does not parse shows unchanged.
export function serverTime(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : `${date.toISOString().slice(0, 16).replace("T", " ")} UTC`;
}

interface TaskActivityProps {
  activity: ApiResult<Page<ActivityEntry>> | null;
  onMore: () => void;
}

export function TaskActivity({ activity, onMore }: TaskActivityProps) {
  return (
    <section className="panel task-activity" aria-labelledby="activity-heading">
      <h3 id="activity-heading">Activity</h3>
      {activity === null && <p>Loading.</p>}
      {activity !== null && activity.kind !== "ok" && activity.kind !== "signed-out" && (
        <p role="alert">The activity could not be loaded.</p>
      )}
      {activity?.kind === "ok" && (
        <>
          <ol className="activity" role="list">
            {activity.data.items.map((entry) => (
              <li key={entry.id}>
                <time dateTime={entry.occurred_at}>{serverTime(entry.occurred_at)}</time>{" "}
                {personName(entry.actor)}: {describe(entry)}
              </li>
            ))}
          </ol>
          {activity.data.next_cursor !== null && (
            <Button variant="outline" type="button" onClick={onMore}>
              Show more activity
            </Button>
          )}
        </>
      )}
    </section>
  );
}
