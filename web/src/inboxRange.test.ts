// Packet 032 round 4 (AT-64.13, PM-125 B): the one range rule of the inbox refresh. The refresh
// reads until it reaches the saved first row after the loaded range, and shows every row above it.
import { expect, test } from "vitest";

import { type InboxRange, readDone, refreshRange } from "./inboxRange";
import type { InboxItem } from "./notificationsApi";

function row(n: number): InboxItem {
  return {
    id: `id-${n}`,
    kind: "assignment",
    to_state: null,
    created_at: "2026-12-10T10:00:00Z",
    read: false,
    actor: { id: "actor", name: "Grace Hopper" },
    task: { id: `task-${n}`, display_id: `T-${n}`, title: `Task ${n}` },
  };
}

const rows = (from: number, count: number) => Array.from({ length: count }, (_, index) => row(from + index));
const ids = (items: InboxItem[]) => items.map((item) => item.id);
// The pages of a list, 50 rows each, as the server reads them from the top.
const pagesOf = (list: InboxItem[]) =>
  Array.from({ length: Math.ceil(list.length / 50) }, (_, index) => ({
    items: list.slice(index * 50, index * 50 + 50),
    next_cursor: index * 50 + 50 < list.length ? `c${index}` : null,
  }));

// 50 loaded rows. Load more would show id-200 first.
const loaded: InboxRange = { items: rows(100, 50), next_cursor: "c-load", next: "id-200" };

// The reads stop only at the saved row, with no page cap
test("readDone stops at the saved row and nowhere else", () => {
  expect(readDone(rows(1, 150), loaded)).toBe(false);
  expect(readDone([...rows(1, 150), row(200)], loaded)).toBe(true);
  expect(readDone(rows(1, 500), { ...loaded, next: null })).toBe(false);
});

// An unchanged inbox shows the same rows, keeps the cursor and the saved row
test("an unchanged inbox shows the same rows", () => {
  const range = refreshRange(pagesOf([...rows(100, 50), ...rows(200, 60)]).slice(0, 2), loaded);
  expect(ids(range.items)).toEqual(ids(rows(100, 50)));
  expect(range.next_cursor).toBe("c-load");
  expect(range.next).toBe("id-200");
});

// Finding 1: 60 new rows (more than one page) above the range and a late row just below its bottom
// row. The refresh reads past every page cap and shows the late row once
test("a late row shows after more than one page of new rows", () => {
  const list = [...rows(300, 60), ...rows(100, 50), row(1), ...rows(200, 60)];
  const pages = pagesOf(list);
  const read: typeof pages = [];
  for (const page of pages) {
    read.push(page);
    if (readDone(read.flatMap((item) => item.items), loaded)) {
      break;
    }
  }
  expect(read).toHaveLength(3);
  const range = refreshRange(read, loaded);
  expect(ids(range.items)).toEqual(ids([...rows(300, 60), ...rows(100, 50), row(1)]));
  expect(range.next).toBe("id-200");
});

// Finding 2: the saved row comes from the load, never from a refresh. A late row that commits next
// to the bottom row before the first refresh shows, and the saved row stays
test("a late row before the first refresh shows and is never the saved row", () => {
  const first = refreshRange(pagesOf([...rows(100, 50), row(1), ...rows(200, 60)]).slice(0, 2), loaded);
  expect(ids(first.items).at(-1)).toBe("id-1");
  expect(first.next).toBe("id-200");
  const second = refreshRange(pagesOf([...rows(100, 50), row(1), row(2), ...rows(200, 60)]).slice(0, 2), first);
  expect(ids(second.items).slice(-2)).toEqual(["id-1", "id-2"]);
  expect(second.next).toBe("id-200");
});

// The saved row is gone: the refresh reads to the end and shows every row, with no cursor
test("a gone saved row reads to the end of the list", () => {
  const range = refreshRange(pagesOf([...rows(100, 50), ...rows(201, 59)]), loaded);
  expect(range.items).toHaveLength(109);
  expect(range.next_cursor).toBeNull();
  expect(range.next).toBeNull();
});

// The read of the saved row failed: the refresh stops at the row after the old bottom row
test("an unknown saved row stops at the row after the old bottom row", () => {
  const range = refreshRange(pagesOf([...rows(100, 50), ...rows(200, 60)]).slice(0, 2), { ...loaded, next: undefined });
  expect(ids(range.items)).toEqual(ids(rows(100, 50)));
  expect(range.next).toBe("id-200");
});
