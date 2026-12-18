// Packet 017: board Sort by (KX-11). A labelled option select and a direction select. While a
// sort is active, the board says that drag to reorder is off.
import { NativeSelect } from "@/components/ui/native-select";

import {
  type BoardOrder,
  type BoardSort,
  SORT_LABELS,
  SORT_OPTIONS,
  type SortDirection,
  isSorted,
} from "./boardSort";

interface SortControlProps {
  order: BoardOrder;
  onChange: (order: BoardOrder) => void;
}

export function SortControl({ order, onChange }: SortControlProps) {
  const sorted = isSorted(order);
  const changeSort = (sort: BoardSort) =>
    onChange({ sort, dir: sort === "manual" ? "asc" : order.dir });
  return (
    <div className="sort-control">
      <label>
        Sort by{" "}
        <NativeSelect value={order.sort} onChange={(event) => changeSort(event.target.value as BoardSort)}>
          {SORT_OPTIONS.map((sort) => (
            <option key={sort} value={sort}>
              {SORT_LABELS[sort]}
            </option>
          ))}
        </NativeSelect>
      </label>
      <label>
        Direction{" "}
        <NativeSelect
          value={order.dir}
          disabled={!sorted}
          onChange={(event) => onChange({ ...order, dir: event.target.value as SortDirection })}
        >
          <option value="asc">Ascending</option>
          <option value="desc">Descending</option>
        </NativeSelect>
      </label>
      {/* A plain paragraph: the board keeps one status line for its announcements. */}
      {sorted && <p className="sort-notice">Sorted by {SORT_LABELS[order.sort]} — drag to reorder is off.</p>}
    </div>
  );
}
