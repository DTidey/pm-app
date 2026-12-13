# Packet 047, review round 3

## Why the purge runs at the confirmed /me answer
- `readColumn()` removes only the entry of the project that the board opens. The entries of other projects stayed with the old account ID.
- The confirmed `/me` answer is the first point where the account is known. `App.tsx` already drops foreign history entries there (PM-33 A). The column purge runs at the same point, before any screen renders.

## Why the focus moves on only from the body
- A failed reload can remove Create task after the form closed. The browser then moves focus to the body.
- The board moves focus to Refresh only when focus is on the body or on the removed button. A user who moved focus elsewhere keeps it.

## Why the board shows the lost-drag notice
- A failed read removes the columns, so the drag hook unmounts. Its cleanup releases the drag gate, but an unmounted component cannot show a notice.
- The board stays mounted, so it wraps the drag state and sets the notice. A denial clears notices by the packet 044 rule, so the board leaves a denial alone.
