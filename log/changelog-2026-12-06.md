# Changelog 2026-12-06: packet 013, the demo slice web screens

Packet: `docs/specs/013-demo-web.md`

## Why no new library

- David asked for a working flow and no new dependencies. Two screens need only `pushState`, `popstate` and `fetch`.
- TanStack Router and TanStack Query are P in ARCHITECTURE.md 3.3. They come with the board filters and the live refetch of Increment 2. A demo packet does not fix their shape early.
- Tailwind CSS v4 is C (DEC-15). The demo uses one plain stylesheet of about 150 lines. The Tailwind packet replaces it. The spec lists the change under "Follow-ups".

## Why every write reloads

- KX-08 (C): on failure, restore the server state and announce the reason. Without optimistic local state, there is nothing to restore. The screen always shows the last server answer.
- After a move, the Move to buttons stay disabled until the reload is done. Otherwise a fast second click sends the old revision and gets a needless 409.
- `useApiData()` numbers each request. An answer that arrives after a newer request started is dropped. A slow focus refresh therefore never replaces the reload after a move.

## Review round 1

- A pending move kept the `reload` of its own render. "Show older Done" during the move changed the loader, but the move then reloaded the recent scope. The newer request won, so the screen showed the recent scope while the state said "all". `reload()` now reads the loader from a ref and stays the same function.
- `reload()` returned early when a newer request replaced its own. A focus refresh during the reload after a move therefore enabled the buttons before the newest answer arrived. `reload()` now waits for the newest request.
- The board region now has its heading while it loads. Refresh clears an old move message.
- Two review suggestions stay as they are. After `invalid_reference`, one remaining team is preselected, as KX-06 says. The storage checks pass because the screens never write storage.

## Codex review, round 2

- Cancel stayed enabled while a create was pending. Submit A, Cancel, reopen and type B. The late answer of A then closed the new form and lost B. The new form also had a fresh pending guard, so a second create was possible. Cancel is now disabled while a create is pending. This is the simplest fix that closes both paths.
- The same check over every control that can unmount a form or a screen found two more cases:
  - The task form rendered only while the board answer was `ok`. A failed focus refresh unmounted it during a pending create. It now stays mounted.
  - A late move or create after navigation called `reload()` of the unmounted screen. The answer was dropped, but the request still went out. `reload()` now does nothing after unmount.
- Show older Done, Show recent Done and Refresh during a pending move were already safe after round 1. Their tests stay.
- KX-05 asks for the exact UTC cutoff. The minute form showed an earlier boundary than the server filter. The cutoff now keeps the seconds and the fraction as text. `Date` keeps milliseconds only, so it converts only the whole seconds of an offset.
- Four commit subjects had the packet number in the scope or the subject. They were reworded with `git filter-branch --msg-filter`. Every tree stayed the same.

## Codex review, round 3

- A move awaited its own reload. When that reload stalled and a focus refresh answered, the move buttons stayed disabled. Every caller of `reload()` now joins one waiting list. The newest answer releases the whole list, also when it fails. A superseded answer is still dropped.
- A `/me` read that was pending when a screen got 401 answered later and signed the user in again. Each read now gets a number. An answer applies only when it is newer than the last applied answer. A 401 or a sign-out marks every earlier read as stale.
- The number rule also covers two related orders. A `/me` answer after a successful sign-out stays ignored. An older OK `/me` answer after a newer 401 answer stays ignored.
- `+25:00` matched the cutoff pattern, but the converted date was invalid. `toISOString()` then threw during render. The note now shows the server value unchanged.
- The stub threw on an unknown request, but `requestJson()` catches a rejected `fetch`. The stub now records each unknown request, and a shared `afterEach` checks the list. No existing test sent an unknown request. A throwaway probe test proved that the check fails.
- The generalising check looked for other calls that can throw on a server value:
  - `fieldErrors()` read `item.loc.length`. A 422 item without `loc` threw in the submit handler and left the form pending.
  - `encodeURIComponent()` throws a URIError for an unpaired surrogate. A task ID with one left the move buttons disabled.
  - Both now end as a normal failure that the screen shows.

## Rounds 4 and 5: account switch and resume

- DEC-29.5 and AC-29: an account switch clears all data before the new user renders. A restored or resumed tab shows no content of another user.
- A `/me` check that returns another user, or no user, hides the screen and clears storage, caches and history state. The screen tree has the user ID as its key.
- Round 5: a 401 during the clearing overtook the switch. `appliedRead` did not detect it, because the sign-out set it to the pending read ID. A session generation counter now detects every change.
- Round 5: the remounted screen of a background switch loaded with the marker. The read that set the session now passes its interaction to the next mount through a context. An effect resets it to "user" after each commit.
- Round 5: a tab that returns from hidden now hides its content with the `hidden` attribute until `/me` answers. The tree stays mounted, so the same user keeps the draft. A failed resume check keeps the content hidden until a later check confirms the user.
- Round 6: a `/me` read sent before a resume or a restore arrived first and showed the old user again. Both events now mark every earlier read as applied and raise the generation counter.

## The interaction marker

- SES-01 item 3: only a direct user action sends `X-PM-Interaction: user`.
- User actions: opening a screen, Refresh, Show older Done, a create, a move and the team list when the Create task form opens.
- Refetches without the marker:
  - the reload after a create or a move, also after a failed move
  - the team reload after a 422
  - every focus refresh.

## Move to as buttons

- 04 section 6 (C): a "Move to" control that works by keyboard and by a simple click or tap.
- A select that sends on change fires on arrow keys in some browsers. A select with a separate Move button needs two steps. One button for each other state is one step, and each button has a clear name inside the group "Move T-n to".

## Viewer screens

- The API denies every board to a Portfolio viewer (403, AC-02). The viewer list therefore shows project names as text. A link only leads to a denial.
- A viewer who opens a board address still sends the request. The screen shows the server's 403 message. The server stays the authority.

## The team select

- The team list of an administrator holds retired teams. The API refuses a retired team as the responsible team of a new task with 422. The select leaves them out.
- KX-06: the select preselects a team only when exactly one choice exists.
- A chosen team that the reloaded list no longer holds is dropped, so the next create cannot send it.

## SPA fallback

- The production Nginx already has `try_files $uri /index.html` on `/`. The proxy image test now also requests `/projects` and `/projects/<uuid>`.
- Vite serves `index.html` for page paths because `appType` defaults to `"spa"`. The config now sets it explicitly. A test checks it, so a later change cannot remove the fallback by accident.

## Tests

- `testSupport.stubApi()` answers by "METHOD path" and fails for any other request. A test therefore sees an unexpected API call at once.
- A mutation check before the commit. Each of these changes made tests fail:
  - a move reload with the marker
  - a fixed revision in the move body
  - a `canWrite()` that always allows.
