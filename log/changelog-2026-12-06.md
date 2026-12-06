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
