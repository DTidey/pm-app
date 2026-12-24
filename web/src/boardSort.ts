// Packet 017: board Sort by on standard fields (KX-11, DEC-24). The sort lives in the page
// address only. It is never saved for the user. The address holds option keys only (DEC-29.5).

//
// Packet 109 (I3-17, KX-11, CF-15): a sort by a custom field is `cf.<key>`, as in the API of
// packet 097. The address holds the key only, never the label (DEC-29.5).

export type BoardSort = "manual" | "task_id" | "title" | "state_entered_at" | "updated_at";
export type FieldSortKey = `cf.${string}`;
export type SortDirection = "asc" | "desc";

export interface BoardOrder {
  sort: BoardSort | FieldSortKey;
  dir: SortDirection;
}

// The key form of a custom field (`KEY_PATTERN` in api/src/pm/modules/fields/enums.py).
export const FIELD_KEY = /^f_[0-9a-hjkmnp-tv-z]{6}$/;
export const FIELD_PREFIX = "cf.";

// The field key of a custom field sort, or null for a standard sort.
export function sortFieldKey(order: BoardOrder): string | null {
  return order.sort.startsWith(FIELD_PREFIX) ? order.sort.slice(FIELD_PREFIX.length) : null;
}

export function fieldSort(key: string): FieldSortKey {
  return `${FIELD_PREFIX}${key}`;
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

function isSort(value: string | null): value is BoardSort | FieldSortKey {
  if (value === null) {
    return false;
  }
  if (value.startsWith(FIELD_PREFIX)) {
    return FIELD_KEY.test(value.slice(FIELD_PREFIX.length));
  }
  return Object.hasOwn(SORT_LABELS, value);
}

export function isSorted(order: BoardOrder): boolean {
  return order.sort !== "manual";
}

// The order in a page address. An unknown sort or direction gives manual order (review round
// 3). Packet 109: a custom field sort with a key of the key form is kept. The board checks the
// field against its Sort by choices and the API answer. A sort without a direction is ascending.
// Manual order has one direction, as on the server.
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
