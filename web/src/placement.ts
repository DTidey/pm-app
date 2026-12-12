// Packet 017: the neighbours of a reorder in the order that the column shows (KX-10). The server
// places the card. It also handles neighbours that left the column in the meantime. Packet 044:
// the drop position of a drag to another column (KX-04, DEC-27), with the same neighbour model.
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

// Packet 044: the drop position in another column. A drop on the card at `index` puts the card
// directly above it. A drop on the column outside its cards (`index` null) puts the card directly
// below the last loaded card. Null for an empty column: the card goes to the bottom (KX-04).
export function crossPlacement(items: TaskCard[], index: number | null): Placement | null {
  if (index !== null && index >= 0 && index < items.length) {
    return ids(items[index - 1], items[index]);
  }
  return items.length > 0 ? ids(items[items.length - 1], undefined) : null;
}
