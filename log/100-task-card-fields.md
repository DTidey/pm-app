# Packet 100: task page and card fields (I3-15)

## 2026-12-24: rerun on top of packets 099 and 102

- The first run stopped before any code, because three API parts were missing. Packet 102 added them. This run uses the packet 102 API as it is.
- The client purge of packet 086 (`fieldPurge.ts`) already clears the values on `view.refetch` and `task.changed {scope}`, in every tab. This packet adds the open editor part only.
- The board purge of packet 029 already removes the whole board answer on `view.refetch`. So the card values need no own purge.

## 2026-12-24: the retirement payload

- The `access.changed` payload of a retirement held only `kind`. The examination cannot find the affected views without the field.
- Options:
  - read the field from the latest audit row: indirect, and an audit row is no event input
  - add `field_id` to the payload, and read the rest in the examination snapshot
  - add `field_id`, `show_on_cards`, the tier, the project and the key to the payload.
- Choice: `field_id` and `show_on_cards`. The tier, the project and the key never change after a retirement. A promotion needs an active field. `show_on_cards` can change while the field is retired, so the payload keeps its value at the change.
- `project_id` stays out of the payload on purpose. `pm.live.affected` reads `project_id` as a scope change of a task.
- `card_field_keys` is read in the snapshot. A key removal writes `column.changed` (packet 102), and the card field route accepts only active keys. So no race loses a board refetch.
- The `contributors_only` payload does not change. AC-25 rule 8 says that the mark has no read effect on task fields.

## 2026-12-24: restore and promotion

- Spec 065 names only the retirement. Spec 102 says that a retirement, a restore or a promotion reaches open boards through this examination.
- A restore returns the field to the same views, so it uses the same rule. The refetch is harmless: the task page purges the values and reloads.
- A promotion keeps every value. "Show on cards" starts off, and packet 102 writes the event of a removed card key. So the examination sends nothing for it. Other task pages gain an empty field at their next reload.

## 2026-12-24: button names

- The existing Playwright tests find the task "Edit" button with `getByRole("button", { name: "Edit" })`. Playwright matches a name by substring. With a field button named "Edit Code", those locators find two buttons as soon as the shared e2e stack holds an organisation field.
- So the field buttons and forms are named "Set" and the label.
- For the same reason, the field section has no live region of its own. Its notices go to the page notice, so page-wide `getByRole("status")` locators keep one match.

## 2026-12-24: "More fields"

- The section reads `GET /api/v1/fields` only after the first open. Quick creation then sends the same requests as before, and the earlier form tests stay unchanged.
- Each open reads again, so a failed read can be tried again. A read of the same record keeps the shown list until it answers. A read of another record holds Create (review round 2).

## 2026-12-24: paint speed

- The board passes one `card_fields` list to every card. A column answer brings a new list object. `useStableCardFields()` keeps the old object while the JSON is equal.
- The paint test records the lists that the cards get. A temporary change that passed the raw list made the test fail, so the test guards the rule.

## 2026-12-24: checks

- No new dependency. `@testing-library/user-event` is not installed, so the Vitest tests use `fireEvent`.

## 2026-12-24: the examination budget

- The first full `make test` failed in the pinned examination tests. The field pass added `seen` entries, one more changes read and one more read of each subscription in the sort loop.
- `seen` belongs to the inbox, comment and team board rules, and the frozen reference of packet 056 compares it. So the field pass keeps its own position, `Subscription.fields_seen`.
- The changes of the examination now come from one read. The sort loop records the lowest position of every rule, and each rule takes the changes after its own position. The query count of spec 056 holds.
- The sort loop reads the topic of a subscription only after the readable check, as before.

## 2026-12-24: review round 2

- Numbers: `Number()` accepts hex, binary and octal text and rounds long decimals. A draft now becomes a number only when it matches a plain decimal and has at most 15 significant digits. A double holds every such decimal exactly. Any other draft goes as typed, and the server refuses it with the field named.
- "More fields": the earlier entry said that the last list stays while a new read runs. That was wrong for a new record: the editors disappeared, and Create sent no `custom_values` without a warning. Now Create waits while the fields of the opened section load. It also waits after a failed read while a filled value cannot show. Keeping the old list was rejected, because it shows fields of the old project.
- Picker: a stale answer now ends the "Searching." state.
- Cards: the packet 102 server sends each card value in full (`card_values()` in `api/src/pm/modules/boards/card_fields.py`). So `.card-fields dd` shows three lines at most, with `line-clamp`. The API does not change.
- Tests: the ninth editor (person) and the three live purge paths go through the task page. The test plan maps each part of brief item 7 to its tests.

## 2026-12-24: review round 3

- Removed options: spec 065 and the packet 086 activity rule show a stored removed option as "(removed option)". So the editors show it too, and the user can clear it. We rejected a drop of the ID in `draftOf()`. With it, a save changes the value and the user does not see the change.
- A save during another write got a null answer and left the editor pending. The form now ends the pending state on a null answer. A purge still closes the form itself.
- A failed field read with a filled value showed the load text. Now a note names the failure, with "Try again" and "Discard field values".
- The changes read: a project board and an administrator task page never advance `seen`. Their cutoff lowered the start of the one changes read in every examination, so the read grew with the age of the tab. Now only the inbox, task page and team board rules lower it with `seen`, and every view lowers it with its field position.
- Generalising check: a stored number of another form now shows in the editor as text. A non-boolean checkbox value shows unchecked in the editor. The test plan lists each case.
