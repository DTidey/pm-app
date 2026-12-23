// Packet 091: the handlers of every board card, as one object that keeps its identity for the life
// of the board. Each handler reads the props of the last committed render when the event comes,
// so it does what the handler of that render did (packets 017, 044, 079). The memoised cards
// (BoardCard.tsx) then render again only when their data or flags change.
import { type DragEvent, useLayoutEffect, useRef, useState } from "react";

import type { BoardColumn as Column, Placement, TaskCard } from "./boardApi";
import type { BoardDrag } from "./boardDrag";
import type { WorkflowState } from "./labels";
import { type ReorderAction, actionPlacement } from "./placement";
import type { Navigate, ReturnState } from "./route";

const ANNOUNCED: Record<ReorderAction, string> = {
  up: "up",
  down: "down",
  top: "to the top",
  bottom: "to the bottom",
};

export interface CardActions {
  move: (card: TaskCard, status: WorkflowState) => void;
  reorder: (id: string, action: ReorderAction) => void;
  dragStart: (id: string, event: DragEvent<HTMLLIElement>) => void;
  dragOver: (id: string, event: DragEvent<HTMLLIElement>) => void;
  drop: (id: string, event: DragEvent<HTMLLIElement>) => void;
  dragEnd: (id: string) => void;
  openTask: Navigate;
  // Packet 096 (BK-01): select or unselect one card in select mode.
  select: (id: string) => void;
}

export interface CardProps {
  columns: Column[];
  drag: BoardDrag;
  onMove?: (card: TaskCard, status: WorkflowState, drop?: Placement) => void;
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  navigate: Navigate;
  returnTo: ReturnState;
  onSelect?: (id: string) => void;
}

// The column and the index of a card in the last committed render.
function find(columns: Column[], id: string): { column: Column; index: number } | null {
  for (const column of columns) {
    const index = column.items.findIndex((item) => item.id === id);
    if (index >= 0) {
      return { column, index };
    }
  }
  return null;
}

export function useCardActions(props: CardProps): CardActions {
  const latest = useRef(props);
  useLayoutEffect(() => {
    latest.current = props;
  });
  const [actions] = useState((): CardActions => {
    const handlers = (id: string) => {
      const found = find(latest.current.columns, id);
      return found === null ? null : latest.current.drag.card(found.column, found.index);
    };
    return {
      move: (card, status) => latest.current.onMove?.(card, status),
      reorder: (id, action) => {
        const { columns, onReorder } = latest.current;
        const found = find(columns, id);
        if (found === null || onReorder === undefined) {
          return;
        }
        const placement = actionPlacement(found.column.items, found.index, action);
        if (placement !== null) {
          onReorder(found.column.items[found.index], placement, ANNOUNCED[action]);
        }
      },
      dragStart: (id, event) => handlers(id)?.onDragStart?.(event),
      dragOver: (id, event) => handlers(id)?.onDragOver?.(event),
      drop: (id, event) => handlers(id)?.onDrop?.(event),
      dragEnd: (id) => handlers(id)?.onDragEnd?.(),
      openTask: (path) => latest.current.navigate(path, latest.current.returnTo),
      select: (id) => latest.current.onSelect?.(id),
    };
  });
  return actions;
}
