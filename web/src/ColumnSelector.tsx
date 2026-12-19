// Packet 047 (KX-09): the labelled column selector of the narrow board. A native select works by
// tap and by keyboard, and each option names the column and its count under the active filters.
import { NativeSelect } from "@/components/ui/native-select";

import type { BoardColumn } from "./boardApi";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";

interface ColumnSelectorProps {
  columns: BoardColumn[];
  chosen: WorkflowState;
  onChoose: (status: WorkflowState) => void;
}

export function ColumnSelector({ columns, chosen, onChoose }: ColumnSelectorProps) {
  return (
    <div className="field column-selector">
      <label htmlFor="board-column-choice">Column</label>
      <NativeSelect
        id="board-column-choice"
        value={chosen}
        onChange={(event) => {
          const next = columns.find((column) => column.status === event.target.value);
          if (next !== undefined) {
            onChoose(next.status);
          }
        }}
      >
        {columns.map((column) => (
          <option key={column.status} value={column.status}>
            {WORKFLOW_LABELS[column.status]} ({column.total})
          </option>
        ))}
      </NativeSelect>
    </div>
  );
}
