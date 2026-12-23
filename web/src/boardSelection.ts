// Packet 096 (BK-01, DEC-52.8): the selection of the board select mode. It holds loaded cards
// only, at most 100 (C, BK-01: "Select all means only the explicitly selected set"). A board
// answer that no longer holds a selected card removes it, with a notice. A live purge clears it.
import { useCallback, useLayoutEffect, useMemo, useRef, useState } from "react";

import type { BoardColumn, TaskCard } from "./boardApi";
import { BULK_MAX } from "./bulkApi";

export const PURGED_SELECTION = "The selection was cleared.";

export interface Selection {
  active: boolean;
  // The selected IDs, as a set for the cards.
  ids: ReadonlySet<string>;
  // The selected loaded cards, in board order: column order, then card order.
  cards: TaskCard[];
  full: boolean;
  notice: string;
  toggleMode: () => void;
  toggle: (id: string) => void;
  clear: () => void;
  purge: () => void;
}

// The selection after one checkbox press. It keeps loaded IDs only, so the cap of 100 counts the
// loaded selected items, never an ID that a reload removed (AC2, AC3).
export function toggled(
  current: ReadonlySet<string>,
  id: string,
  loaded: ReadonlySet<string>,
): ReadonlySet<string> {
  const next = new Set([...current].filter((kept) => loaded.has(kept)));
  if (next.has(id)) {
    next.delete(id);
  } else if (loaded.has(id) && next.size < BULK_MAX) {
    next.add(id);
  }
  return next;
}

// The IDs of the loaded items, for the toggles. It follows the last committed render.
export function useLoadedIds(items: { id: string }[]): { current: ReadonlySet<string> } {
  const loaded = useRef<ReadonlySet<string>>(new Set());
  useLayoutEffect(() => {
    loaded.current = new Set(items.map((item) => item.id));
  }, [items]);
  return loaded;
}

export function leftNotice(count: number): string {
  return count === 1
    ? "1 selected task is no longer shown. It left the selection."
    : `${count} selected tasks are no longer shown. They left the selection.`;
}

export function useSelection(columns: BoardColumn[] | null): Selection {
  const [active, setActive] = useState(false);
  const [ids, setIds] = useState<ReadonlySet<string>>(() => new Set());
  const [notice, setNotice] = useState("");
  const loaded = useMemo(
    () => (columns ?? []).flatMap((column) => column.items),
    [columns],
  );
  // A reload that removed selected cards: they leave before the paint.
  useLayoutEffect(() => {
    if (ids.size === 0) {
      return;
    }
    const present = new Set(loaded.map((card) => card.id));
    const kept = [...ids].filter((id) => present.has(id));
    if (kept.length !== ids.size) {
      setNotice(leftNotice(ids.size - kept.length));
      setIds(new Set(kept));
    }
  }, [loaded, ids]);
  const cards = useMemo(() => loaded.filter((card) => ids.has(card.id)), [loaded, ids]);
  const loadedIds = useLoadedIds(loaded);
  const toggle = useCallback(
    (id: string) => {
      setNotice("");
      setIds((current) => toggled(current, id, loadedIds.current));
    },
    [loadedIds],
  );
  const clear = useCallback(() => {
    setIds(new Set());
    setNotice("");
  }, []);
  const toggleMode = useCallback(() => {
    setActive((on) => !on);
    clear();
  }, [clear]);
  const purge = useCallback(() => {
    setIds(new Set());
    setNotice(PURGED_SELECTION);
  }, []);
  // The cap reads the loaded selected cards, never the raw set (AC2).
  return { active, ids, cards, full: cards.length >= BULK_MAX, notice, toggleMode, toggle, clear, purge };
}
