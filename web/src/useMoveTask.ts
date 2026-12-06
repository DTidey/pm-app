// Packet 013: Move to (KX-08). One narrow move at a time. Success and failure both reload the
// board from the server. A failure announces its reason (KX-08 failure rule, D-05).
import { useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";
import { type TaskCard, moveTask } from "./boardApi";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";

const MOVE_FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  conflict: "This task changed. The board is reloaded.",
  forbidden: "You cannot move this task. The board is reloaded.",
  "not-found": "This task is no longer available. The board is reloaded.",
};
const MOVE_FAILED = "The move failed. The board is reloaded.";

export function useMoveTask(
  csrfToken: string,
  reload: (interaction: Interaction) => Promise<void>,
  onSignedOut: () => void,
  report: (notice: string, alert: string) => void,
) {
  const [moving, setMoving] = useState(false);
  const movingRef = useRef(false);

  const move = async (card: TaskCard, status: WorkflowState) => {
    if (movingRef.current) {
      return;
    }
    movingRef.current = true;
    setMoving(true);
    report("", "");
    const outcome = await moveTask(card, status, csrfToken);
    if (outcome.kind === "signed-out") {
      onSignedOut();
      return;
    }
    if (outcome.kind === "ok") {
      report(`${card.display_id} moved to ${WORKFLOW_LABELS[status]}.`, "");
    } else {
      report("", MOVE_FAILURES[outcome.kind] ?? MOVE_FAILED);
    }
    // A reload after a write is a refetch, without the marker (SES-01 item 3). The buttons stay
    // disabled until it is done, so the next move uses the revisions of the reloaded card.
    await reload("background");
    movingRef.current = false;
    setMoving(false);
  };

  return { moving, move };
}
