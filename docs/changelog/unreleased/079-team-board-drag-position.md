### Added
- Drag, the drop position and the reorder controls on the team board, build packet I3-03 of spec 065 (packet `079-team-board-drag-position`):
  - a drag within a column and the Up, Down, Top and Bottom controls reorder the card on the team board only
  - a drag to another column places the card at the drop position on the team board. On the project board, the card goes to the bottom of that column
  - while a sort is active, the reorder controls are off. A drag to another column then places the card at the bottom on both boards
- Back to board restores the loaded pages and the scroll position on both boards (KX-07 usable position, build packet I3-04 of spec 065). The position lives in page memory for the signed-in session only. A reload, sign-out, an account switch and a session end drop it (packet `079-team-board-drag-position`).
