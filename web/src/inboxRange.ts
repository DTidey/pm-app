// Packet 032 round 4 (AT-64.13, DEC-45 build-plan condition 1, PM-125 B): the range of the open
// inbox across refreshes, with one rule. When a page loads (the first page or a Load more), the
// client saves `next`: the first row after the loaded range, the row that Load more shows first.
// `next` is null when the loaded page was the last one. A refresh reads from the top, with no page
// cap, until it reaches `next` (or the end of the list), and it shows every row above `next`. So
// every late row above `next` shows, also after many new rows, and no row after the range shows.
// Time plays no part (spec 025 section f).
import type { InboxItem } from "./notificationsApi";

export interface ReadPage {
  items: InboxItem[];
  next_cursor: string | null;
}

export interface InboxRange {
  items: InboxItem[];
  next_cursor: string | null;
  // The first row after the range. Null: the range ends the list. Undefined: not known, because
  // the read of the row after a loaded page failed.
  next: string | null | undefined;
}

// Append `more` to `items`, without a second copy of an ID.
export function mergeById(items: InboxItem[], more: InboxItem[]): InboxItem[] {
  const seen = new Set(items.map((item) => item.id));
  const merged = [...items];
  for (const item of more) {
    if (!seen.has(item.id)) {
      seen.add(item.id);
      merged.push(item);
    }
  }
  return merged;
}

// The index of the first row that the refresh does not show: `next`, or, when `next` is not known,
// the row after the old bottom row. -1: no such row in `items` yet.
function stopAt(items: InboxItem[], old: InboxRange): number {
  if (old.next === null) {
    return -1;
  }
  if (old.next !== undefined) {
    return items.findIndex((item) => item.id === old.next);
  }
  const bottom = old.items.at(-1)?.id;
  const index = items.findIndex((item) => item.id === bottom);
  return index >= 0 && index < items.length - 1 ? index + 1 : -1;
}

// The refresh reads until it holds the row where it stops. Else it reads to the end of the list.
// With no old rows (for example after a 404 removed the last one), one page is enough.
export function readDone(items: InboxItem[], old: InboxRange): boolean {
  return old.items.length === 0 || stopAt(items, old) >= 0;
}

// The range that a refresh shows: every row above the stop row. The Load more cursor of the loaded
// range stays, because its anchor row is still above the stop row.
export function refreshRange(pages: ReadPage[], old: InboxRange): InboxRange {
  const items = pages.reduce<InboxItem[]>((all, page) => mergeById(all, page.items), []);
  if (old.items.length === 0) {
    // No loaded range to keep: the first page, and its next row is not read yet.
    const first = pages[0];
    return { items: first.items, next_cursor: first.next_cursor, next: first.next_cursor === null ? null : undefined };
  }
  const stop = stopAt(items, old);
  if (stop < 0) {
    return { items, next_cursor: null, next: null };
  }
  return { items: items.slice(0, stop), next_cursor: old.next_cursor, next: items[stop].id };
}
