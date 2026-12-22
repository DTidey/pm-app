// Packet 079 (I3-04, KX-07 usable position, DEC-47.17, DEC-52.15 A): Back to board restores the
// loaded pages and the scroll position of the board visit. A session-bound store in page memory
// holds them, never browser storage. The app shell owns it with the text memory, so sign-out, an
// account switch and a session end drop it (AC-29 rule 7). The history state holds only a random
// key into the store (DEC-29.5): no count, no offset and no card ID.
import type { BoardColumn } from "./boardApi";
import type { WorkflowState } from "./labels";

// The number of board visits that the store keeps. The oldest visit goes first.
export const POSITION_LIMIT = 20;

export interface BoardPosition {
  // The number of loaded cards of each column when the user left the board.
  counts: Partial<Record<WorkflowState, number>>;
  // The first card in the viewport, with its distance from the top of the viewport.
  anchor: { id: string; top: number } | null;
  // The scroll offset of the page, for a board where the anchor card is gone.
  scroll: number;
}

export class PositionMemory {
  private readonly entries = new Map<string, BoardPosition>();

  save(key: string, position: BoardPosition): void {
    this.entries.delete(key); // a saved visit becomes the newest
    this.entries.set(key, position);
    for (const oldest of this.entries.keys()) {
      if (this.entries.size <= POSITION_LIMIT) {
        break;
      }
      this.entries.delete(oldest);
    }
  }

  read(key: string): BoardPosition | null {
    return this.entries.get(key) ?? null;
  }

  get size(): number {
    return this.entries.size;
  }
}

const KEY_LETTERS = "abcdefghijklmnopqrstuvwxyz";
const KEY_LENGTH = 20;

// A random key of letters only. It names no record and holds no number of the board.
export function newPositionKey(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(KEY_LENGTH));
  return Array.from(bytes, (byte) => KEY_LETTERS[byte % KEY_LETTERS.length]).join("");
}

export function isPositionKey(value: unknown): value is string {
  return typeof value === "string" && /^[a-z]{20}$/.test(value);
}

// The attribute that marks a card element with its task ID (BoardColumn.tsx).
export const CARD_ATTRIBUTE = "data-card-id";

// The position of the board now: the loaded counts of the columns, the first card in the viewport
// and the scroll offset.
export function capturePosition(columns: BoardColumn[]): BoardPosition {
  const counts: Partial<Record<WorkflowState, number>> = {};
  for (const column of columns) {
    counts[column.status] = column.items.length;
  }
  return { counts, anchor: firstVisibleCard(), scroll: window.scrollY };
}

function firstVisibleCard(): BoardPosition["anchor"] {
  let best: BoardPosition["anchor"] = null;
  for (const element of document.querySelectorAll<HTMLElement>(`[${CARD_ATTRIBUTE}]`)) {
    const box = element.getBoundingClientRect();
    const visible = box.bottom > 0 && box.top < window.innerHeight && box.height > 0;
    const id = element.getAttribute(CARD_ATTRIBUTE);
    if (visible && id !== null && (best === null || box.top < best.top)) {
      best = { id, top: box.top };
    }
  }
  return best;
}

// Scroll the anchor card back to its place in the viewport, or use the stored offset when the
// anchor card is not on the page.
export function restoreScroll(position: BoardPosition): void {
  const anchor = position.anchor;
  const element =
    anchor === null
      ? null
      : Array.from(document.querySelectorAll<HTMLElement>(`[${CARD_ATTRIBUTE}]`)).find(
          (each) => each.getAttribute(CARD_ATTRIBUTE) === anchor.id,
        );
  if (anchor !== null && element !== undefined && element !== null) {
    const top = element.getBoundingClientRect().top + window.scrollY - anchor.top;
    window.scrollTo({ top: Math.max(0, top), left: 0 });
    return;
  }
  window.scrollTo({ top: position.scroll, left: 0 });
}
