// Packet 064 (UX-01): the coloured status chip of a workflow state. The text is the state label,
// so the colour is never the only cue (WCAG 1.4.1).
import type { ReactNode } from "react";

import { Badge } from "@/components/ui/badge";

import { WORKFLOW_LABELS, type WorkflowState } from "./labels";

export function StatusBadge({ status, children }: { status: WorkflowState; children?: ReactNode }) {
  return (
    <Badge variant={status}>
      <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
      {children ?? WORKFLOW_LABELS[status]}
    </Badge>
  );
}
