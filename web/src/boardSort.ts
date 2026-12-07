// Packet 017: board Sort by on standard fields (KX-11, DEC-24). The sort lives in the page
// address only. It is never saved for the user. The address holds option keys only (DEC-29.5).

export type BoardSort = "manual" | "task_id" | "title" | "state_entered_at" | "updated_at";
export type SortDirection = "asc" | "desc";

export interface BoardOrder {
  sort: BoardSort;
  dir: SortDirection;
}

export const MANUAL_ORDER: BoardOrder = { sort: "manual", dir: "asc" };

export const SORT_LABELS: Record<BoardSort, string> = {
  manual: "Manual order",
  task_id: "Task ID",
  title: "Title",
  state_entered_at: "Time entered the column",
  updated_at: "Last updated",
};

export const SORT_OPTIONS = Object.keys(SORT_LABELS) as BoardSort[];

function isSort(value: string | null): value is BoardSort {
  return value !== null && Object.hasOwn(SORT_LABELS, value);
}

export function isSorted(order: BoardOrder): boolean {
  return order.sort !== "manual";
}

// The order in a page address. An unknown sort or direction gives manual order (review round
// 3). A sort without a direction is ascending. Manual order has one direction, as on the server.
export function parseOrder(search: string): BoardOrder {
  const params = new URLSearchParams(search);
  const sort = params.get("sort");
  const dir = params.get("dir") ?? "asc";
  if (!isSort(sort) || sort === "manual" || (dir !== "asc" && dir !== "desc")) {
    return MANUAL_ORDER;
  }
  return { sort, dir };
}

// The query of an order, without "?". Manual order adds nothing.
export function orderQuery(order: BoardOrder): string {
  return isSorted(order) ? `sort=${order.sort}&dir=${order.dir}` : "";
}
