// Packet 032 round 3 (AT-64.13, AC6, AC8): the range rules of the inbox refresh.
import { expect, test } from "vitest";

import { type InboxRange, pageRange, readDone, refreshRange } from "./inboxRange";
import type { InboxItem } from "./notificationsApi";

function row(n: number): InboxItem {
  return {
    id: `id-${n}`,
    kind: "assignment",
    created_at: "2026-12-10T10:00:00Z",
    read: false,
    actor: { id: "actor", name: "Grace Hopper" },
    task: { id: `task-${n}`, display_id: `T-${n}`, title: `Task ${n}` },
  };
}

const rows = (from: number, count: number) => Array.from({ length: count }, (_, index) => row(from + index));
const ids = (items: InboxItem[]) => items.map((item) => item.id);

// Finding 1: while the old bottom row is present and last, the reads go on. The page cap applies
// only when the old bottom row is absent
test("readDone goes on past a present bottom row and caps only an absent one", () => {
  expect(readDone(rows(1, 3), null, 0)).toBe(true);
  expect(readDone(rows(1, 100), "id-100", 50)).toBe(false);
  expect(readDone(rows(1, 101), "id-100", 50)).toBe(true);
  expect(readDone(rows(1, 99), "id-0", 50)).toBe(false);
  expect(readDone(rows(1, 100), "id-0", 50)).toBe(true);
});

// An unchanged inbox: the shown rows and the cursor stay. The first row after them is the boundary
test("refreshRange keeps an unchanged user range and learns the boundary", () => {
  const old = pageRange(rows(1, 50), "c50");
  const range = refreshRange(
    [
      { items: rows(1, 50), next_cursor: "r50" },
      { items: rows(51, 50), next_cursor: "r100" },
    ],
    old,
  );
  expect(ids(range.items)).toEqual(ids(rows(1, 50)));
  expect(range.anchor).toBe("id-50");
  expect(range.next_cursor).toBe("r50");
  expect(range.boundary).toBe("id-51");
});

// Late rows between the old bottom row and the boundary show. The kept cursor anchors on a shown
// row, so Load more after it neither skips nor repeats a row
test("refreshRange shows the late rows before the boundary", () => {
  const old: InboxRange = { items: rows(1, 50), next_cursor: "r50", anchor: "id-50", boundary: "id-51" };
  const late = [row(900), row(901)];
  const range = refreshRange(
    [
      { items: rows(1, 50), next_cursor: "r50" },
      { items: [...late, ...rows(51, 48)], next_cursor: "r100" },
    ],
    old,
  );
  expect(ids(range.items)).toEqual([...ids(rows(1, 50)), "id-900", "id-901"]);
  expect(range.anchor).toBe("id-50");
  expect(range.next_cursor).toBe("r50");
  expect(range.boundary).toBe("id-51");
});

// The old bottom row is gone: the range ends at the end of the read page that holds the old count,
// and the cursor of that page matches the last shown row
test("refreshRange ends at a page end when the old bottom row is gone", () => {
  const old = pageRange(rows(1, 50), "c50");
  const range = refreshRange(
    [
      { items: rows(2, 50), next_cursor: "r51" },
      { items: rows(52, 50), next_cursor: "r101" },
    ],
    { ...old, items: [...old.items.slice(0, 49), row(0)] },
  );
  // Position 50 of the old count is on page one, so the range ends at its last row
  expect(range.items.at(-1)?.id).toBe("id-51");
  expect(range.anchor).toBe("id-51");
  expect(range.next_cursor).toBe("r51");
  expect(range.boundary).toBe("id-52");
});

// The old range held the whole list: every row read is new, and the list ends with no cursor
test("refreshRange shows every row read when the old range was the whole list", () => {
  const old = pageRange(rows(1, 3), null);
  const range = refreshRange([{ items: [row(0), ...rows(1, 3), row(9)], next_cursor: null }], old);
  expect(ids(range.items)).toEqual(["id-0", "id-1", "id-2", "id-3", "id-9"]);
  expect(range.next_cursor).toBeNull();
  expect(range.anchor).toBeNull();
});
