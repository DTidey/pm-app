// Packet 017: the neighbours of a reorder in the order that the column shows (KX-10). The server
// places the card. It also handles neighbours that left the column in the meantime.
import type { Placement, TaskCard } from "./boardApi";

export type ReorderAction = "up" | "down" | "top" | "bottom";

function ids(before: TaskCard | undefined, after: TaskCard | undefined): Placement {
  const placement: { before_id?: string; after_id?: string } = {};
  if (before !== undefined) {
    placement.before_id = before.id;
  }
  if (after !== undefined) {
    placement.after_id = after.id;
  }
  return placement;
}

// The placement of a non-drag action on the card at `index`. Null when the action cannot act.
export function actionPlacement(
  items: TaskCard[],
  index: number,
  action: ReorderAction,
): Placement | null {
  if (action === "top" || action === "bottom") {
    return { to: action };
  }
  if (action === "up") {
    return index > 0 ? ids(items[index - 2], items[index - 1]) : null;
  }
  return index < items.length - 1 ? ids(items[index + 1], items[index + 2]) : null;
}

// The placement of a drop of the card at `from` onto the card at `to` in the same column: the
// card takes the place of the target card.
export function dropPlacement(items: TaskCard[], from: number, to: number): Placement | null {
  if (from === to || from < 0 || to < 0) {
    return null;
  }
  return from < to ? ids(items[to], items[to + 1]) : ids(items[to - 1], items[to]);
}
