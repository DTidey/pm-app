// Packet 044: drag and drop on the project board, for every column at once. Packet 017 built the
// drag within one column (KX-10). A drop in another column now moves the card with a drop
// position on this board (KX-04, DEC-27). The server puts it at the bottom of that column on the
// team board. While a sort is active, the drop sends no position, so the card goes to the bottom
// of the destination column on both boards (KX-04, KX-11). A drop in the same column is off then.
//
// The board queue rule stays (useBoard): while a board request runs or waits, no card is
// draggable. Nothing moves on screen before the server answers.
import { type DragEvent, useState } from "react";

import type { BoardColumn as Column, Placement, TaskCard } from "./boardApi";
import type { WorkflowState } from "./labels";
import { crossPlacement, dropPlacement } from "./placement";

export interface DragActions {
  // Absent for a Portfolio viewer: no card is draggable.
  onMove?: (card: TaskCard, status: WorkflowState, drop?: Placement) => void;
  // Absent while a sort is active (KX-11): no drop in the same column, and no drop position.
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
}

type Handlers<T extends HTMLElement> = {
  draggable?: boolean;
  onDragStart?: (event: DragEvent<T>) => void;
  onDragOver?: (event: DragEvent<T>) => void;
  onDrop?: (event: DragEvent<T>) => void;
  onDragEnd?: () => void;
};

export interface BoardDrag {
  dragging: string | null;
  card: (column: Column, index: number) => Handlers<HTMLLIElement>;
  column: (column: Column) => Handlers<HTMLElement>;
}

function locate(columns: Column[], id: string | null) {
  for (const column of columns) {
    const index = column.items.findIndex((item) => item.id === id);
    if (index >= 0) {
      return { column, index };
    }
  }
  return null;
}

export function useBoardDrag(columns: Column[], actions: DragActions, busy: boolean): BoardDrag {
  const [dragging, setDragging] = useState<string | null>(null);
  const { onMove, onReorder } = actions;
  const enabled = onMove !== undefined && !busy;

  // `index` is the card that took the drop, or null for the column outside its cards.
  const drop = (target: Column, index: number | null) => {
    const from = locate(columns, dragging);
    setDragging(null);
    if (from === null || onMove === undefined) {
      return;
    }
    const card = from.column.items[from.index];
    if (from.column.status !== target.status) {
      const position = onReorder === undefined ? null : crossPlacement(target.items, index);
      onMove(card, target.status, position ?? undefined);
      return;
    }
    const placement = index === null ? null : dropPlacement(target.items, from.index, index);
    if (placement !== null && onReorder !== undefined) {
      onReorder(card, placement, "to a new place");
    }
  };
  const allowDrop = (event: DragEvent<HTMLElement>) => {
    if (dragging !== null) {
      event.preventDefault(); // allows the drop
    }
  };

  return {
    dragging,
    card: (column, index) => {
      if (!enabled) {
        return {};
      }
      const card = column.items[index];
      return {
        draggable: true,
        onDragStart: (event) => {
          setDragging(card.id);
          // Firefox starts a drag only with data. The ID is a server ID, not user text.
          event.dataTransfer?.setData("text/plain", card.id);
          if (event.dataTransfer) {
            event.dataTransfer.effectAllowed = "move";
          }
        },
        onDragOver: allowDrop,
        onDrop: (event) => {
          event.preventDefault();
          event.stopPropagation(); // the column does not take this drop again
          drop(column, index);
        },
        onDragEnd: () => setDragging(null),
      };
    },
    column: (column) => {
      if (!enabled) {
        return {};
      }
      return {
        onDragOver: allowDrop,
        onDrop: (event) => {
          event.preventDefault();
          drop(column, null);
        },
      };
    },
  };
}
