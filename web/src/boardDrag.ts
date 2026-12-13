// Packet 044: drag and drop on the project board, for every column at once. Packet 017 built the
// drag within one column (KX-10). A drop in another column now moves the card with a drop
// position on this board (KX-04, DEC-27). The server puts it at the bottom of that column on the
// team board. While a sort is active, the drop sends no position, so the card goes to the bottom
// of the destination column on both boards (KX-04, KX-11). A drop in the same column is off then.
//
// The board queue rule stays (useBoard): while a board request runs or waits, no drag starts and
// no drop is taken. Nothing moves on screen before the server answers.
//
// Review round 2 (Codex findings 2 and 3): the drag captures the card, its column and its
// revisions when it starts. A reload during the drag can change them. The drop then sends nothing
// and says why, so a stale drag never sends newer revisions (CON-01, KX-08). The drag-end cleanup
// stays active while the board is busy, and a drop counts only when the drag started on this board.
//
// Packet 047 round 2 (RT-02): the narrow view renders one column. A viewport change, a column
// choice or a load can remove the dragged card from the page. The browser then sends its dragend
// to a detached node, and React never sees it. So the drag ends when the layout changes or its
// card is no longer rendered in its start column. The deferred background load then runs once.
import { type DragEvent, useEffect, useRef, useState } from "react";

import type { BoardColumn as Column, Placement, TaskCard } from "./boardApi";
import type { WorkflowState } from "./labels";
import { crossPlacement, dropPlacement } from "./placement";

// The data type of a card drag on this board. A file or text dragged from elsewhere lacks it.
export const CARD_DRAG_TYPE = "application/x-pm-card";
export const STALE_DRAG = "This card changed during the drag. Drag it again.";
export const LOST_DRAG = "The board view changed during the drag. Drag the card again.";

export interface DragActions {
  // Absent for a Portfolio viewer: no card is draggable.
  onMove?: (card: TaskCard, status: WorkflowState, drop?: Placement) => void;
  // Absent while a sort is active (KX-11): no drop in the same column, and no drop position.
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  // A drop that sends nothing, with the reason.
  onCancel: (reason: string) => void;
  // Round 3 (RT-02): true while a drag runs, so the board defers its background loads.
  onDragState?: (active: boolean) => void;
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

// What the drag saw when it started.
interface Dragged {
  card: TaskCard;
  status: WorkflowState;
  layout: string;
}

// Packet 047 round 2: the columns that the board renders, and a key of the layout (the wide view,
// or the narrow view with its chosen column).
export interface DragView {
  visible: Column[];
  layout: string;
}

function rendered(view: DragView, dragged: Dragged): boolean {
  const column = view.visible.find((each) => each.status === dragged.status);
  return column?.items.some((item) => item.id === dragged.card.id) ?? false;
}

function ours(event: DragEvent<HTMLElement>): boolean {
  return Array.from(event.dataTransfer?.types ?? []).includes(CARD_DRAG_TYPE);
}

// The card at drop time, when it is still in the column of the drag start with the same
// revisions. Null otherwise.
function unchanged(columns: Column[], dragged: Dragged) {
  const column = columns.find((each) => each.status === dragged.status);
  const index = column?.items.findIndex((item) => item.id === dragged.card.id) ?? -1;
  if (column === undefined || index < 0) {
    return null;
  }
  const now = column.items[index];
  const same =
    now.workflow_revision === dragged.card.workflow_revision &&
    now.scope_revision === dragged.card.scope_revision;
  return same ? { column, index, card: now } : null;
}

export function useBoardDrag(
  columns: Column[],
  actions: DragActions,
  busy: boolean,
  view: DragView,
): BoardDrag {
  const [dragged, setDragged] = useState<Dragged | null>(null);
  const { onMove, onReorder, onCancel, onDragState } = actions;
  // Packet 047 round 4: with one column shown, a drag can only reorder. A sort turns the reorder
  // off (KX-11), so a sorted narrow board starts no drag. Move to stays.
  const reorderOnly = view.visible.length < 2;
  const enabled = onMove !== undefined && !busy && !(reorderOnly && onReorder === undefined);
  const report = useRef(onDragState);
  report.current = onDragState;
  // The columns go away (a denial, another project): the drag ends with them.
  useEffect(() => () => report.current?.(false), []);
  const track = (next: Dragged | null) => {
    setDragged(next);
    report.current?.(next !== null);
  };
  // Round 2: the dragged card left the page, so no dragend comes. End the drag and say why.
  const lost = dragged !== null && (dragged.layout !== view.layout || !rendered(view, dragged));
  const cancel = useRef(onCancel);
  cancel.current = onCancel;
  useEffect(() => {
    if (lost) {
      setDragged(null);
      report.current?.(false);
      cancel.current(LOST_DRAG);
    }
  }, [lost]);

  // `index` is the card that took the drop, or null for the column outside its cards.
  const drop = (target: Column, index: number | null) => {
    const started = dragged;
    if (started === null || onMove === undefined) {
      track(null);
      return;
    }
    act(started, target, index, onMove);
    track(null); // after the action, so its request runs before a deferred load
  };
  type Move = NonNullable<DragActions["onMove"]>;
  const act = (started: Dragged, target: Column, index: number | null, move: Move) => {
    const from = unchanged(columns, started);
    if (from === null) {
      onCancel(STALE_DRAG);
      return;
    }
    if (from.column.status !== target.status) {
      const position = onReorder === undefined ? null : crossPlacement(target.items, index);
      move(from.card, target.status, position ?? undefined);
      return;
    }
    const placement = index === null ? null : dropPlacement(target.items, from.index, index);
    if (placement !== null && onReorder !== undefined) {
      onReorder(from.card, placement, "to a new place");
    }
  };
  const allowDrop = (event: DragEvent<HTMLElement>) => {
    if (dragged !== null && ours(event)) {
      event.preventDefault(); // allows the drop
    }
  };
  const takeDrop = (target: Column, index: number | null) => (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    event.stopPropagation(); // a card drop does not reach its column again
    if (ours(event)) {
      drop(target, index);
    }
  };
  const end = () => track(null); // also while busy: a cancelled drag leaves nothing behind

  return {
    dragging: dragged?.card.id ?? null,
    card: (column, index) => {
      if (!enabled) {
        return { onDragEnd: end };
      }
      const card = column.items[index];
      return {
        draggable: true,
        onDragStart: (event) => {
          track({ card, status: column.status, layout: view.layout });
          // Firefox starts a drag only with data. The ID is a server ID, not user text.
          event.dataTransfer?.setData(CARD_DRAG_TYPE, card.id);
          event.dataTransfer?.setData("text/plain", card.id);
          if (event.dataTransfer) {
            event.dataTransfer.effectAllowed = "move";
          }
        },
        onDragOver: allowDrop,
        onDrop: takeDrop(column, index),
        onDragEnd: end,
      };
    },
    column: (column) => {
      if (!enabled) {
        return {};
      }
      return { onDragOver: allowDrop, onDrop: takeDrop(column, null) };
    },
  };
}
