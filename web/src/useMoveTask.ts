// Packet 013: Move to (KX-08). One narrow move at a time. Success and failure both reload the
// board from the server. A failure announces its reason (KX-08 failure rule, D-05). Packet 017
// review round 1: the message says "The board is reloaded." only after the reload worked. A
// failed reload shows the board's own load message instead.
import { useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";
import type { ReloadKind } from "./useApiData";
import { type TaskCard, moveTask } from "./boardApi";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";

const MOVE_FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  conflict: "This task changed.",
  forbidden: "You cannot move this task.",
  "not-found": "This task is no longer available.",
};
const MOVE_FAILED = "The move failed.";
const BOARD_RELOADED = "The board is reloaded.";

export function useMoveTask(
  csrfToken: string,
  reload: (interaction: Interaction) => Promise<ReloadKind>,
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
    }
    // A reload after a write is a refetch, without the marker (SES-01 item 3). The buttons stay
    // disabled until it is done, so the next move uses the revisions of the reloaded card.
    const reloaded = await reload("background");
    if (outcome.kind !== "ok") {
      const reason = MOVE_FAILURES[outcome.kind] ?? MOVE_FAILED;
      report("", reloaded === "ok" ? `${reason} ${BOARD_RELOADED}` : reason);
    }
    movingRef.current = false;
    setMoving(false);
  };

  return { moving, move };
}
