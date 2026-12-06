// Packet 017: Load more for each column (KX-04). The board answer gives the first page of each
// column. Load more appends the next page. A changed column (409) or a cursor that the server
// refuses (400) reloads the loaded range of that column, as the server returns it.
import { useState } from "react";

import type { ApiResult, Interaction } from "./api";
import type { BoardColumn, ColumnPage, ColumnRequest, ProjectBoard } from "./boardApi";
import type { WorkflowState } from "./labels";

export type FetchColumn = (
  status: WorkflowState,
  request: Pick<ColumnRequest, "cursor" | "limit">,
  interaction: Interaction,
) => Promise<ApiResult<ColumnPage>>;

// Columns that changed after the board answer. They belong to that answer only, so a new board
// answer (a reload, a move, another sort) drops them.
interface Changed {
  board: ProjectBoard;
  columns: Partial<Record<WorkflowState, BoardColumn>>;
}

const FIRST_PAGE = 50;
const MAX_PAGE = 200;
const COLUMN_CHANGED = "This column changed. It is reloaded.";
const LOAD_FAILED = "More cards could not be loaded. The column is reloaded.";

export function useColumnPages(
  board: ProjectBoard | null,
  fetchColumn: FetchColumn,
  onSignedOut: () => void,
  report: (notice: string, alert: string) => void,
) {
  const [changed, setChanged] = useState<Changed | null>(null);
  const [loading, setLoading] = useState<WorkflowState | null>(null);

  const columns: BoardColumn[] =
    board?.columns.map((column) =>
      changed?.board === board ? (changed.columns[column.status] ?? column) : column,
    ) ?? [];

  const columnOf = (status: WorkflowState) => columns.find((column) => column.status === status);

  const replace = (owner: ProjectBoard, column: BoardColumn) => {
    setChanged((previous) => ({
      board: owner,
      columns: { ...(previous?.board === owner ? previous.columns : {}), [column.status]: column },
    }));
  };

  const pageOf = (page: ColumnPage, items = page.items): BoardColumn => ({
    status: page.status,
    items,
    total: page.total,
    next_cursor: page.next_cursor,
  });

  // KX-04: reload the loaded range of one column from the server (at least the first page).
  const reloadColumn = async (status: WorkflowState) => {
    const owner = board;
    const loaded = columnOf(status)?.items.length ?? 0;
    if (owner === null) {
      return;
    }
    const limit = Math.min(Math.max(loaded, FIRST_PAGE), MAX_PAGE);
    const outcome = await fetchColumn(status, { limit }, "background");
    if (outcome.kind === "signed-out") {
      onSignedOut();
    } else if (outcome.kind === "ok") {
      replace(owner, pageOf(outcome.data));
    }
  };

  const loadMore = async (status: WorkflowState) => {
    const owner = board;
    const current = columnOf(status);
    if (owner === null || current?.next_cursor == null || loading !== null) {
      return;
    }
    setLoading(status);
    report("", "");
    const outcome = await fetchColumn(status, { cursor: current.next_cursor }, "user");
    if (outcome.kind === "signed-out") {
      onSignedOut();
    } else if (outcome.kind === "ok") {
      replace(owner, pageOf(outcome.data, [...current.items, ...outcome.data.items]));
    } else {
      report("", outcome.kind === "conflict" ? COLUMN_CHANGED : LOAD_FAILED);
      await reloadColumn(status);
    }
    setLoading(null);
  };

  return { columns, loading, loadMore, reloadColumn };
}
