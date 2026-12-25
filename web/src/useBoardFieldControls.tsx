// Packet 109 (I3-17, CF-13, CF-15, AC-29 rule 3): the custom field part of the board screen. It
// holds the offered fields, the person names of the summary and the field round, and it runs the
// upkeep that removes an unavailable filter or sort. A purge drops the offered fields and the
// names, and the new field round remounts the field controls, so no picker answer of before the
// purge shows. Round 3: moved out of `BoardScreen` with no change of behaviour.
import { type ReactNode, useState } from "react";

import type { OnSignedOut, ApiResult } from "./api";
import type { BoardTarget } from "./boardApi";
import { BoardFieldFilters } from "./BoardFieldFilters";
import { type ApplyUpkeep, useBoardFieldUpkeep } from "./boardFieldUpkeep";
import type { BoardFilters, FieldNames } from "./boardFilters";
import type { BoardOrder } from "./boardSort";
import type { FieldDefinition } from "./fieldsApi";
import type { FieldPerson } from "./taskApi";
import type { BoardView } from "./useBoard";
import { useBoardFields } from "./useBoardFields";

interface FieldControlsInput {
  target: BoardTarget;
  result: ApiResult<BoardView> | null;
  readable: boolean;
  onSignedOut: OnSignedOut;
  filters: BoardFilters;
  order: BoardOrder;
  onChange: (filters: BoardFilters) => void;
  apply: ApplyUpkeep;
}

export interface FieldControls {
  offered: FieldDefinition[] | null;
  fieldNames: FieldNames;
  controls: ReactNode;
  purge: () => void;
  refresh: () => void;
}

export function useBoardFieldControls(input: FieldControlsInput): FieldControls {
  const { target, result, filters, order } = input;
  const boardFields = useBoardFields(target, input.readable || result?.kind === "invalid", input.onSignedOut);
  const offered = boardFields.choices.fields;
  const [names, setNames] = useState<ReadonlyMap<string, string>>(() => new Map());
  const [round, setRound] = useState(0);
  const addNames = (people: FieldPerson[]) =>
    setNames((known) => new Map([...known, ...people.map((person) => [person.id, person.name] as const)]));
  useBoardFieldUpkeep(result, offered, filters, order, input.apply);
  const controls = (
    <BoardFieldFilters
      key={round}
      target={target}
      fields={offered}
      failed={boardFields.choices.failed}
      filters={filters}
      onChange={input.onChange}
      names={names}
      onNames={addNames}
      send={(call) => call()}
      stale={() => false}
    />
  );
  const purge = () => {
    boardFields.reset();
    setNames(new Map());
    setRound((count) => count + 1);
  };
  return { offered, fieldNames: { fields: offered, people: names }, controls, purge, refresh: boardFields.refresh };
}
