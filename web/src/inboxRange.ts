// Packet 032 round 3 (AT-64.13, DEC-45 build-plan condition 1, AC6, AC8): the range of the open
// inbox across refreshes. The user range is the first page plus each Load more. A refresh reads
// again from the top and a little past the old bottom row, but it shows only:
// - the rows up to the old bottom row, also the late rows inside that range
// - the late rows next to the old bottom row: the rows between it and `boundary`, the first row
//   after the range that the last refresh read
// - every row read, when the old range held the whole list (no cursor): all of them are new.
// Rows past that are look-ahead rows. They are not shown, so an unchanged inbox shows the same
// rows and reads the same pages on each refresh. Time plays no part (spec 025 section f).
//
// Load more reads after `next_cursor`. The server anchors a cursor on a row ID. The kept cursor
// always anchors on a shown row, the latest one that has a cursor, and Load more merges by ID. So
// Load more never skips or repeats a row.
import { INBOX_PAGE_SIZE, type InboxItem } from "./notificationsApi";

export interface ReadPage {
  items: InboxItem[];
  next_cursor: string | null;
}

export interface InboxRange {
  items: InboxItem[];
  next_cursor: string | null;
  // The row that `next_cursor` anchors on. Null when `next_cursor` is null.
  anchor: string | null;
  // The first row after the range that the last refresh read. Null when unknown.
  boundary: string | null;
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

// The range of a first page or of a Load more answer: the user range ends at its last row.
export function pageRange(items: InboxItem[], next_cursor: string | null): InboxRange {
  return { items, next_cursor, anchor: next_cursor === null ? null : (items.at(-1)?.id ?? null), boundary: null };
}

// The refresh reads until it holds the old bottom row and one row after it, or the cursor ends.
// Only when the old bottom row is absent (read in the Unread filter, or purged) do the reads end at
// one page more than the old row count. With no old rows, one page is enough.
export function readDone(items: InboxItem[], bottom: string | null, shownCount: number): boolean {
  if (bottom === null) {
    return true;
  }
  const index = items.findIndex((item) => item.id === bottom);
  if (index >= 0) {
    return index < items.length - 1;
  }
  return items.length >= shownCount + INBOX_PAGE_SIZE;
}

// The index of the last shown row after a refresh.
function lastShown(items: InboxItem[], pages: ReadPage[], old: InboxRange): number {
  const bottom = old.items.at(-1)?.id ?? null;
  const index = bottom === null ? -1 : items.findIndex((item) => item.id === bottom);
  if (bottom === null) {
    return pages[0].items.length - 1;
  }
  // The old range held the whole list. No row was after it, so every row read after it is new.
  if (old.next_cursor === null) {
    return items.length - 1;
  }
  if (index >= 0) {
    const edge = old.boundary === null ? -1 : items.findIndex((item) => item.id === old.boundary);
    return edge > index ? edge - 1 : index;
  }
  // The old bottom row is gone: show through the end of the read page that holds the old count.
  let end = -1;
  for (const page of pages) {
    end = Math.max(end, items.findIndex((item) => item.id === page.items.at(-1)?.id));
    if (end >= old.items.length - 1) {
      break;
    }
  }
  return end;
}

// The latest shown row that has a cursor: the end of a read page, or the old anchor.
function keptCursor(shown: InboxItem[], pages: ReadPage[], old: InboxRange) {
  const position = (id: string | null) => (id === null ? -1 : shown.findIndex((item) => item.id === id));
  let best = { next_cursor: null as string | null, anchor: null as string | null, at: -1 };
  const candidates = [
    { next_cursor: old.next_cursor, anchor: old.anchor },
    ...pages.map((page) => ({ next_cursor: page.next_cursor, anchor: page.items.at(-1)?.id ?? null })),
  ];
  for (const candidate of candidates) {
    const at = position(candidate.anchor);
    if (at >= 0 && at >= best.at) {
      best = { ...candidate, at };
    }
  }
  return { next_cursor: best.next_cursor, anchor: best.next_cursor === null ? null : best.anchor };
}

// The range that a refresh shows, from the pages it read and the range shown before it.
export function refreshRange(pages: ReadPage[], old: InboxRange): InboxRange {
  const items = pages.reduce<InboxItem[]>((all, page) => mergeById(all, page.items), []);
  const end = lastShown(items, pages, old);
  const shown = items.slice(0, end + 1);
  const cursor = keptCursor(shown, pages, old);
  // All rows read and shown, and the last page ended the list: nothing more to load.
  const ended = pages.at(-1)?.next_cursor === null && end === items.length - 1;
  return {
    items: shown,
    next_cursor: ended ? null : cursor.next_cursor,
    anchor: ended ? null : cursor.anchor,
    boundary: items[end + 1]?.id ?? null,
  };
}
