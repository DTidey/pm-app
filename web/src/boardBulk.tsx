// Packet 096 (I3-10, BK-01, BK-02, DEC-52.8): the select mode of a board screen. The selection,
// the bulk flow, the Select toggle, the selection bar and the Dialog. A purge or a denial clears
// the selection and closes the Dialog (AC-29).
import { useCallback } from "react";

import { Button } from "@/components/ui/button";

import type { OnSignedOut } from "./api";
import type { BoardColumn, BoardTarget } from "./boardApi";
import { type Selection, useSelection } from "./boardSelection";
import { BULK_PREVIEW_ID, BoardSelectionBar } from "./BoardSelectionBar";
import { type BulkFlow, BulkDialog, type Runner, enabledControl, useBulkFlow } from "./BulkDialog";

const SELECT_TOGGLE_ID = "bulk-select-toggle";

interface BulkOptions {
  csrfToken: string;
  onSignedOut: OnSignedOut;
  columns: BoardColumn[] | null;
  run: Runner;
  // After a confirmed batch: the notice and the board reload of the screen.
  onChanged: (notice: string) => void;
}

export interface BoardBulk {
  selection: Selection;
  flow: BulkFlow;
  // A purge or a denied board read: no selected task and no preview stay.
  clear: () => void;
}

export function useBoardBulk(options: BulkOptions): BoardBulk {
  const { csrfToken, onSignedOut, columns, run, onChanged } = options;
  const selection = useSelection(columns);
  const flow = useBulkFlow({
    csrfToken,
    onSignedOut,
    run,
    onDone: (done) => {
      selection.clear();
      onChanged(`${done.changed_count} of ${done.count} selected tasks changed.`);
    },
  });
  const { purge } = selection;
  const { reset } = flow;
  const clear = useCallback(() => {
    purge();
    reset();
  }, [purge, reset]);
  return { selection, flow, clear };
}

export function SelectToggle({ bulk }: { bulk: BoardBulk }) {
  return (
    <Button
      id={SELECT_TOGGLE_ID}
      variant="outline"
      type="button"
      aria-pressed={bulk.selection.active}
      onClick={() => {
        bulk.selection.toggleMode();
        bulk.flow.reset();
      }}
    >
      Select
    </Button>
  );
}

interface ModeProps {
  bulk: BoardBulk;
  target: BoardTarget;
  shown: boolean;
  run: Runner;
  onSignedOut: OnSignedOut;
}

// The selection bar while the board shows, the purge notice while it does not, and the Dialog.
export function BoardSelectMode({ bulk, target, shown, run, onSignedOut }: ModeProps) {
  const { selection, flow } = bulk;
  return (
    <>
      {selection.active && shown && (
        <BoardSelectionBar
          target={target}
          selection={selection}
          flow={flow}
          run={run}
          onSignedOut={onSignedOut}
        />
      )}
      {selection.active && !shown && selection.notice !== "" && (
        <p role="status">{selection.notice}</p>
      )}
      <BulkDialog flow={flow} returnFocus={() => enabledControl(BULK_PREVIEW_ID, SELECT_TOGGLE_ID)} />
    </>
  );
}
