// Packet 017: board Sort by (KX-11). A labelled option select and a direction select. While a
// sort is active, the board says that drag to reorder is off.
//
// Packet 109 (I3-17, KX-11, CF-15, DEC-27): after the five standard options, the select offers
// every active sortable field of the board: organisation fields on both boards, and the project's
// custom fields on a project board only. Fields that are not on cards count (DEC-27). The server
// puts the cards with no value last in both directions (CF-15), and the notice says so.
import { NativeSelect } from "@/components/ui/native-select";

import { sortableFields } from "./boardFieldFilters";
import {
  type BoardOrder,
  SORT_LABELS,
  SORT_OPTIONS,
  type SortDirection,
  fieldSort,
  isSorted,
  sortFieldKey,
} from "./boardSort";
import type { FieldDefinition } from "./fieldsApi";

interface SortControlProps {
  order: BoardOrder;
  onChange: (order: BoardOrder) => void;
  // Packet 109: the fields that the board offers. Null until they load and after a purge.
  fields?: FieldDefinition[] | null;
}

// A project field can have the label of an organisation field, so it says that it is one.
export function fieldLabel(field: FieldDefinition): string {
  return field.tier === "project" ? `${field.label} (project field)` : field.label;
}

function sortLabel(order: BoardOrder, fields: FieldDefinition[]): string {
  const key = sortFieldKey(order);
  if (key === null) {
    return SORT_LABELS[order.sort as keyof typeof SORT_LABELS];
  }
  const field = fields.find((each) => each.key === key);
  return field === undefined ? "a custom field" : fieldLabel(field);
}

export function SortControl({ order, onChange, fields = null }: SortControlProps) {
  const sorted = isSorted(order);
  const sortable = sortableFields(fields ?? []);
  const key = sortFieldKey(order);
  // While the fields load, the chosen field sort keeps an option, so the select shows it.
  const pending = key !== null && !sortable.some((field) => field.key === key);
  const changeSort = (sort: string) =>
    onChange({ sort: sort as BoardOrder["sort"], dir: sort === "manual" ? "asc" : order.dir });
  return (
    <div className="sort-control">
      <label>
        Sort by{" "}
        <NativeSelect value={order.sort} onChange={(event) => changeSort(event.target.value)}>
          {SORT_OPTIONS.map((sort) => (
            <option key={sort} value={sort}>
              {SORT_LABELS[sort]}
            </option>
          ))}
          {sortable.length > 0 && (
            <optgroup label="Custom fields">
              {sortable.map((field) => (
                <option key={field.key} value={fieldSort(field.key)}>
                  {fieldLabel(field)}
                </option>
              ))}
            </optgroup>
          )}
          {pending && <option value={order.sort}>Custom field</option>}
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
      {sorted && <SortNotice order={order} sortable={sortable} />}
    </div>
  );
}

// A plain paragraph: the board keeps one status line for its announcements. Round 3: split out of
// `SortControl` with no change of output.
function SortNotice({ order, sortable }: { order: BoardOrder; sortable: FieldDefinition[] }) {
  return (
    <p className="sort-notice">
      Sorted by {sortLabel(order, sortable)} — drag to reorder is off.
      {sortFieldKey(order) !== null && " Cards with no value come last."}
    </p>
  );
}
