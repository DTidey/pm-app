# Packet 139: search keeps no old page during a reload

## 2026-12-27: where the clear goes

- `reload` clears `shown`, `moreFor` and `shownSession` directly after it counts the new load, before `setResult(null)`. The refs and the state then change in the same step.
- `loadMore` reads `shown` first. A null `shown` makes it return before it sends anything. So a Load more during a reload sends no request.
- A Load more answer checks `shown.current !== from`. With `shown` null, that check refuses the late answer. The `loads` counter also refuses it. So the existing rule stays, with two guards.
- `show` sets all three refs from each answer, so the page after the answer does not change.

## 2026-12-27: `loadingMore`

- The brief names the three refs only. `loadingMore` keeps its value until the reload answer, and `show` then sets it to false.
- While `result` is null, the page shows "Searching." and no Load more button. So the value has no visible effect in that time.

## 2026-12-27: the test

- The page calls `reload` on mount and from Try again. Try again shows only after a failure, when `shown` is already null. So the page alone cannot show the defect. The tests use `renderHook`, as the My tasks test "the hook sends no Load more while a reload is in flight" does.
- The AC1 test fails on main: the Load more during the reload sends the old cursor. The AC2 test passes on main, because the existing rule already drops the late answer. It guards that rule with the fix.

## 2026-12-27: the Board.tsx IDs

- David Tidey decided on 2026-12-27 that the `offered` set and the `verdicts` map of `Board.tsx` are not unreadable data under AC-29. They hold IDs and no names (DEC-29.5). The spec decision log records it, and the packet does not change `Board.tsx`.
