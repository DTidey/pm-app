// Packet 017: the manual reorder (KX-10). One write at a time. Nothing moves on screen before
// the server answers. Success and failure both reload the loaded range of the column, which
// also gives a fresh Load more cursor.
import { useRef, useState } from "react";

import type { ApiResult } from "./api";
import { type Placement, type TaskCard, reorderTask } from "./boardApi";
import type { WorkflowState } from "./labels";

const REORDER_FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  conflict: "This card moved. The column is reloaded.",
  forbidden: "You cannot reorder this task. The column is reloaded.",
  "not-found": "This task is no longer available. The column is reloaded.",
};
const REORDER_FAILED = "The reorder failed. The column is reloaded.";

export function useReorderTask(
  csrfToken: string,
  reloadColumn: (status: WorkflowState) => Promise<void>,
  onSignedOut: () => void,
  report: (notice: string, alert: string) => void,
) {
  const [reordering, setReordering] = useState(false);
  const reorderingRef = useRef(false);

  // `where` completes the announcement, for example "up" in "T-12 moved up.".
  const reorder = async (card: TaskCard, placement: Placement, where: string) => {
    if (reorderingRef.current) {
      return;
    }
    reorderingRef.current = true;
    setReordering(true);
    report("", "");
    const outcome = await reorderTask(card, placement, csrfToken);
    if (outcome.kind === "signed-out") {
      onSignedOut();
      return;
    }
    if (outcome.kind === "ok") {
      report(`${card.display_id} moved ${where}.`, "");
    } else {
      report("", REORDER_FAILURES[outcome.kind] ?? REORDER_FAILED);
    }
    await reloadColumn(card.status);
    reorderingRef.current = false;
    setReordering(false);
  };

  return { reordering, reorder };
}
