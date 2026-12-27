// Packet 109 (I3-17, AC-29 rule 3, ARCHITECTURE.md 5.3): the board keeps its custom field filters
// and its sort inside what the board offers. A filter or a sort leaves, with a notice, never a
// blank board, when:
// - the board answer holds `field_notice` (packet 097): a retired, unknown or unavailable field.
//   With `sort_reset`, the board returns to the manual order.
// - the API refuses a `cf.` parameter or the sort with 422: the notice repeats the refusal.
// - the API answers `invalid_reference` and a selected option is no longer an option of its field.
// - the offered fields load without the field, or with a type that has no such filter or sort.
//   After a purge (a retirement, a lost access), the fields load again and this rule removes the
//   field's filter value and sort.
import { useEffect, useRef } from "react";

import type { ApiResult } from "./api";
import {
  availableOrder,
  filterKeys,
  staleOptions,
  unavailableFilterKeys,
  withoutKeys,
  withoutValues,
} from "./boardFieldFilters";
import type { BoardFilters } from "./boardFilters";
import { type BoardOrder, FIELD_KEY, FIELD_PREFIX, MANUAL_ORDER, sortFieldKey } from "./boardSort";
import type { FieldDefinition } from "./fieldsApi";
import type { BoardView } from "./useBoard";

export const FILTER_REMOVED = "A custom field filter is not available and was removed.";
export const SORT_RESET = "The sort field is not available. The board shows the manual order.";
export const OPTION_REMOVED = "A custom field filter option is not available and was removed.";
export const ADDRESS_FILTER_REMOVED = "A custom field filter in the page address is not valid and was removed.";

export type ApplyUpkeep = (filters: BoardFilters, order: BoardOrder, notice: string) => void;

interface Change {
  filters: BoardFilters;
  order: BoardOrder;
  notices: string[];
}

function dropKeys(change: Change, keys: string[], sortReset: boolean, filterNotice: string, sortNotice: string) {
  const set = filterKeys(change.filters);
  if (keys.some((key) => set.includes(key))) {
    change.filters = withoutKeys(change.filters, keys);
    change.notices.push(filterNotice);
  }
  const sortKey = sortFieldKey(change.order);
  if (sortKey !== null && (sortReset || keys.includes(sortKey))) {
    change.order = MANUAL_ORDER;
    change.notices.push(sortNotice);
  }
}

const PARAM = new RegExp(`^${FIELD_PREFIX.replace(".", "\\.")}(f_[0-9a-hjkmnp-tv-z]{6})(?:\\.(?:from|to))?$`);

// The 422 items of the request that name a custom field filter or the sort.
function refusals(result: ApiResult<BoardView>): { keys: string[]; sort: boolean; message: string } | null {
  if (result.kind !== "invalid") {
    return null;
  }
  const keys: string[] = [];
  let sort = false;
  let message = "";
  for (const item of result.items) {
    const name = item.loc[0] === "query" ? item.loc[1] : undefined;
    if (typeof name !== "string") {
      continue;
    }
    const matched = PARAM.exec(name);
    if (matched !== null && FIELD_KEY.test(matched[1])) {
      keys.push(matched[1]);
    } else if (name === "sort") {
      sort = true;
    } else {
      continue;
    }
    message ||= item.msg;
  }
  return keys.length > 0 || sort ? { keys, sort, message } : null;
}

function answerChange(
  result: ApiResult<BoardView>,
  fields: FieldDefinition[] | null,
  change: Change,
): void {
  if (result.kind === "ok") {
    const notice = result.data.board.field_notice;
    if (notice != null) {
      dropKeys(change, notice.keys, notice.sort_reset, FILTER_REMOVED, SORT_RESET);
    }
    return;
  }
  const refused = refusals(result);
  if (refused !== null) {
    const said = refused.message === "" ? "" : ` (${refused.message})`;
    dropKeys(
      change,
      refused.keys,
      refused.sort,
      `The board refused a custom field filter${said}. The filter was removed.`,
      `The board refused the sort${said}. The board shows the manual order.`,
    );
    return;
  }
  if (result.kind === "invalid-reference" && fields !== null) {
    const stale = staleOptions(change.filters, fields);
    if (Object.keys(stale).length > 0) {
      change.filters = withoutValues(change.filters, stale);
      change.notices.push(OPTION_REMOVED);
    }
  }
}

function fieldsChange(fields: FieldDefinition[], change: Change): void {
  const gone = unavailableFilterKeys(change.filters, fields);
  if (gone.length > 0) {
    change.filters = withoutKeys(change.filters, gone);
    change.notices.push(FILTER_REMOVED);
  }
  const order = availableOrder(change.order, fields);
  if (order !== change.order) {
    change.order = order;
    change.notices.push(SORT_RESET);
  }
}

export function useBoardFieldUpkeep(
  result: ApiResult<BoardView> | null,
  fields: FieldDefinition[] | null,
  filters: BoardFilters,
  order: BoardOrder,
  apply: ApplyUpkeep,
): void {
  const latest = useRef({ filters, order, apply });
  latest.current = { filters, order, apply };
  // Each answer and each field list is examined once.
  const seenResult = useRef<ApiResult<BoardView> | null>(null);
  const seenFields = useRef<FieldDefinition[] | null>(null);
  useEffect(() => {
    // Packet 138 (AC-29 rules 3 and 9): only the purge sets the answer or the fields back to null,
    // so the refs drop the purged values at once. A reload brings a new object, examined as before.
    if (result === null) {
      seenResult.current = null;
    }
    if (fields === null) {
      seenFields.current = null;
    }
    const change: Change = { filters: latest.current.filters, order: latest.current.order, notices: [] };
    if (result !== null && result !== seenResult.current) {
      const waits = result.kind === "invalid-reference" && fields === null;
      if (!waits) {
        seenResult.current = result;
        answerChange(result, fields, change);
      }
    }
    if (fields !== null && fields !== seenFields.current) {
      seenFields.current = fields;
      fieldsChange(fields, change);
    }
    if (change.notices.length > 0) {
      latest.current.apply(change.filters, change.order, [...new Set(change.notices)].join(" "));
    }
  }, [result, fields]);
}
