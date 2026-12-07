// Packet 017: the manual reorder (KX-10). One write at a time. Nothing moves on screen before
// the server answers. Success and failure both reload the loaded range of the column, which
// also gives a fresh Load more cursor. Review round 1: a message says that the column is
// reloaded only after the reload succeeded. A failed reload shows its own alert.
import { useRef, useState } from "react";

import type { ApiResult } from "./api";
import { type Placement, type TaskCard, reorderTask } from "./boardApi";
import type { WorkflowState } from "./labels";
import { type ReloadOutcome, withReload } from "./useColumnPages";

const REORDER_FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  conflict: "This card moved.",
  forbidden: "You cannot reorder this task.",
  "not-found": "This task is no longer available.",
};
const REORDER_FAILED = "The reorder failed.";

export function useReorderTask(
  csrfToken: string,
  reloadColumn: (status: WorkflowState) => Promise<ReloadOutcome>,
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
    const notice = outcome.kind === "ok" ? `${card.display_id} moved ${where}.` : "";
    if (notice !== "") {
      report(notice, "");
    }
    const reload = await reloadColumn(card.status);
    if (outcome.kind === "ok") {
      if (reload.kind === "failed") {
        report(notice, reload.message);
      }
    } else {
      report("", withReload(REORDER_FAILURES[outcome.kind] ?? REORDER_FAILED, reload));
    }
    reorderingRef.current = false;
    setReordering(false);
  };

  return { reordering, reorder };
}
