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
