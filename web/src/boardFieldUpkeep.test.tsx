// Packet 138 (AC-29 rules 3 and 9): `useBoardFieldUpkeep` drops the purged board answer and the
// purged field list at once, and still examines each later answer and field list once.
import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { ApiResult } from "./api";
import { board, card } from "./testSupport";
import { type ApplyUpkeep, FILTER_REMOVED, OPTION_REMOVED, useBoardFieldUpkeep } from "./boardFieldUpkeep";
import { NO_FILTERS, type BoardFilters } from "./boardFilters";
import { type BoardOrder, MANUAL_ORDER } from "./boardSort";
import type { FieldDefinition, FieldOption } from "./fieldsApi";
import { storedStrings } from "./queryDataTestSupport";
import type { BoardView } from "./useBoard";

afterEach(cleanup);

const KEY = "f_abc234";
const SECRET = "Secret plan";
const FIELD_LABEL = "Secret stage";
const OPTION: FieldOption = { id: "opt-1", label: "Kept option", colour: "blue" as FieldOption["colour"], order: 1 };
const FILTERED: BoardFilters = { ...NO_FILTERS, fieldValues: { [KEY]: ["opt-1"] } };
const STALE: BoardFilters = { ...NO_FILTERS, fieldValues: { [KEY]: ["opt-gone"] } };

function field(label = FIELD_LABEL): FieldDefinition {
  return {
    id: "0190f000-0000-7000-8000-000000000001",
    key: KEY,
    tier: "organisation",
    record_type: "task",
    project_id: null,
    label,
    help_text: null,
    type: "single_select",
    settings: { options: [OPTION] },
    display_order: 1,
    state: "active",
    revision: 1,
    required_on_create: false,
    show_on_cards: true,
    contributors_only: false,
    show_in_summary: false,
  };
}

function answer(title: string, keys: string[] = []): ApiResult<BoardView> {
  const shown = board([{ ...card(5, "todo"), title }]);
  return {
    kind: "ok",
    data: {
      board: { ...shown, field_notice: keys.length > 0 ? { keys, sort_reset: false } : null },
      order: MANUAL_ORDER,
      done: "recent",
      filters: NO_FILTERS,
      generation: 0,
      session: null,
    } as BoardView,
  };
}

interface Props {
  result: ApiResult<BoardView> | null;
  fields: FieldDefinition[] | null;
  filters: BoardFilters;
  apply: ApplyUpkeep;
}

function Probe({ result, fields, filters, apply }: Props) {
  const order: BoardOrder = MANUAL_ORDER;
  useBoardFieldUpkeep(result, fields, filters, order, apply);
  return null;
}

function mount(first: Props) {
  const host = document.createElement("div");
  document.body.append(host);
  const view = render(
    <div data-testid="probe">
      <Probe {...first} />
    </div>,
    { container: host },
  );
  const rerender = (next: Props) =>
    view.rerender(
      <div data-testid="probe">
        <Probe {...next} />
      </div>,
    );
  const held = () => storedStrings(host, view.getByTestId("probe")).filter((text) => [SECRET, FIELD_LABEL].includes(text));
  return { rerender, held };
}

test("AC1: the purge drops the held board answer and field list at once", () => {
  const apply = vi.fn();
  const base = { filters: NO_FILTERS, apply };
  const probe = mount({ ...base, result: answer(SECRET), fields: [field()] });
  expect(probe.held()).toEqual([SECRET, FIELD_LABEL]); // the control: the read finds both values
  probe.rerender({ ...base, result: null, fields: null });
  expect(probe.held()).toEqual([]);
  expect(apply).not.toHaveBeenCalled();
});

test("AC2: after the purge, a reload answer with a field notice removes the filter once", () => {
  const apply = vi.fn();
  const base = { filters: FILTERED, apply };
  const fields = [field()];
  const probe = mount({ ...base, result: answer(SECRET), fields });
  probe.rerender({ ...base, result: null, fields });
  const reload = answer("Kept card", [KEY]);
  probe.rerender({ ...base, result: reload, fields });
  probe.rerender({ ...base, result: reload, fields });
  expect(apply).toHaveBeenCalledTimes(1);
  expect(apply).toHaveBeenCalledWith(expect.objectContaining({ fieldValues: {} }), MANUAL_ORDER, FILTER_REMOVED);
});

// Adversarial: the board answer stays while only the fields are purged. The same answer object is
// not examined again, so its notice does not repeat.
test("adversarial: a purge of the fields alone does not examine the kept answer again", () => {
  const apply = vi.fn();
  const base = { filters: FILTERED, apply };
  const kept = answer(SECRET, [KEY]);
  const probe = mount({ ...base, result: kept, fields: [field()] });
  expect(apply).toHaveBeenCalledTimes(1);
  probe.rerender({ ...base, result: kept, fields: null });
  probe.rerender({ ...base, result: kept, fields: [field()] });
  expect(apply).toHaveBeenCalledTimes(1);
});

// Adversarial: after the purge, an unknown reference answer waits for the fields that load again,
// then removes the stale option once.
test("adversarial: an invalid reference answer after the purge waits for the reloaded fields", () => {
  const apply = vi.fn();
  const base = { filters: STALE, apply };
  const probe = mount({ ...base, result: answer(SECRET), fields: [field()] });
  probe.rerender({ ...base, result: null, fields: null });
  const refused: ApiResult<BoardView> = { kind: "invalid-reference" };
  probe.rerender({ ...base, result: refused, fields: null });
  expect(apply).not.toHaveBeenCalled();
  probe.rerender({ ...base, result: refused, fields: [field()] });
  probe.rerender({ ...base, result: refused, fields: [field()] });
  expect(apply).toHaveBeenCalledTimes(1);
  expect(apply).toHaveBeenCalledWith(expect.objectContaining({ fieldValues: {} }), MANUAL_ORDER, OPTION_REMOVED);
});

// Adversarial: the reloaded field list no longer holds the field of the filter. The list is a new
// object after the purge, so the hook examines it and removes the filter.
test("adversarial: a reloaded field list without the filtered field removes the filter", () => {
  const apply = vi.fn();
  const base = { filters: FILTERED, apply };
  const probe = mount({ ...base, result: answer(SECRET), fields: [field()] });
  probe.rerender({ ...base, result: null, fields: null });
  probe.rerender({ ...base, result: answer("Kept card"), fields: [] });
  expect(apply).toHaveBeenCalledTimes(1);
  expect(apply).toHaveBeenCalledWith(expect.objectContaining({ fieldValues: {} }), MANUAL_ORDER, FILTER_REMOVED);
});

// Adversarial: a purge before any answer (both still null) changes nothing and applies nothing.
test("adversarial: a purge before the first answer applies nothing", () => {
  const apply = vi.fn();
  const base = { filters: FILTERED, apply };
  const probe = mount({ ...base, result: null, fields: null });
  probe.rerender({ ...base, result: null, fields: null });
  expect(probe.held()).toEqual([]);
  expect(apply).not.toHaveBeenCalled();
});
