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
