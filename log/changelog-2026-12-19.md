# Packet 064, round 7 (Codex review of 6967ac0)

## Unread count and the session
- Round 6 lifted the count into App state, so the count outlived the session until the reader mounted again. The reader reported null on mount, but the count still stayed in memory after a sign-out.
- The count now carries the key of the session and role that read it. App shows it only for that key and drops it when the inbox indicator goes away. With the key in place, the reader no longer reports null on mount. A test without the key showed the old count after an account switch.

## Licence notices of the CSS and of build helpers
- The Vite licence plugin reads the module IDs of the JS chunks only. It skips CSS assets and virtual modules. So Tailwind CSS (the CSS bundle), the module preload polyfill of Vite and the runtime helpers of Rolldown had no notice.
- An unminified build names the source of each module. It showed exactly eleven packages and the application.
- A post plugin in `vite.config.ts` appends the three notices and fails the build when a notice is missing. The Dockerfile copies only `vite.config.ts` and `src/`, so the plugin lives in the config file. The web package has no Node type definitions, so the plugin imports `node:fs` dynamically.

## Menu click in Safari
- Safari does not focus a native button on click. The Collapsible closes the panel, and a focused search box in it becomes hidden. The open-change handler now focuses the Menu button when the focus was in the panel. No Safari run took place.

## Landmarks
- Main renders the user bar links in a plain element. Packet 064 had added a `nav` named "Main". The links now sit in a `div`, and a ref replaces the CSS selector of the widening focus rule.

# Packet 064, round 8 (Codex review of dc5ab4c)

## Stale count after a role round trip
- The key of the stored count holds the user, the role and the session epoch. A role change and back gives the old key again, so the old count matched before a fresh count arrived.
- App now drops the stored count in the render where `/me` confirms another key. The new key then starts with no count.

## Licence guard
- Vite writes `## <name> - <version>` for each bundled package and adds the licence text only when it finds a licence file. The guard checked the heading only.
- `missingNotices()` now needs a copyright or permission line below each heading. The "Used in" line of an added notice does not count. The test builds the complete report from the real licence files through `?raw` imports.

# Packet 064, round 9 (Codex review of fcc19f2)

## Why a count generation replaces the key
- The round 8 key held the user, the role and the session epoch. Two role changes in one React update that end on the first role give the same key, so no new request started.
- The epoch changes only with the user or a session end. A new session of the same user and role kept the key too.
- The cause is that the key describes a state, not a change. A counter that adds 1 for each confirmed change cannot return to an earlier value.
- The `/me` apply step adds 1 when the user, the role or the CSRF token changes. The CSRF token comes from the session token, so it is new for each session and stable within one.
- The reader is keyed by the generation, so each generation sends a fresh request. An answer of an unmounted reader does not report. The stored count keeps its generation, and App shows it only for the current one.
