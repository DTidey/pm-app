// Packet 013: display names of the API values (KB-01, PR-02, PR-03).

export type WorkflowState = "todo" | "in_progress" | "blocked" | "done";
export type LifecycleStatus = "planned" | "active" | "on_hold" | "completed" | "cancelled";
export type Priority = "low" | "medium" | "high";
export type Visibility = "organisation" | "restricted";

// KX-01: the fixed column order.
export const WORKFLOW_STATES: WorkflowState[] = ["todo", "in_progress", "blocked", "done"];

export const WORKFLOW_LABELS: Record<WorkflowState, string> = {
  todo: "To Do",
  in_progress: "In Progress",
  blocked: "Blocked",
  done: "Done",
};

// Packet 157 (D-06): why a task is effectively archived, in the order of the server list.
export type ArchiveLabel = "archived" | "project_archived";

export const ARCHIVE_LABELS: Record<ArchiveLabel, string> = {
  archived: "Archived",
  project_archived: "Project archived",
};

export const LIFECYCLE_LABELS: Record<LifecycleStatus, string> = {
  planned: "Planned",
  active: "Active",
  on_hold: "On Hold",
  completed: "Completed",
  cancelled: "Cancelled",
};

export const PRIORITY_LABELS: Record<Priority, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
};

export const VISIBILITY_LABELS: Record<Visibility, string> = {
  organisation: "Organisation",
  restricted: "Restricted",
};

// Packet 154 (PR-02, PR-05, DEC-22): the manual RAG rating. `not_rated` is the value of a project
// with no rating (DEC-62.11).
export type RagRating = "red" | "amber" | "green" | "not_rated";

export const RAG_LABELS: Record<RagRating, string> = {
  red: "Red",
  amber: "Amber",
  green: "Green",
  not_rated: "Not rated",
};
