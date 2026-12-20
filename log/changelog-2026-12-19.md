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

# Packet 063, round 2 (Codex review of db19ee3)

## Why a stub answers every matching write
- `holdRequest()` held the first matching request and passed later ones to the server. So a second write of a denied action reached the server, and the comment of `deny()` was false.
- Every matching request now gets the same answer, and `count()` counts them. Each test that expects one write checks that `count()` is 1. The denied tests then read the stored state of all six actions.

## Why the conflict tests read the write itself
- The alert text alone does not prove a conflict. A 403 or a network failure gives other texts, but a later change of the messages can hide the cause.
- The tests now check the stale value in the write and the status 409 of the answer. The stale value is the old revisions, the column `todo` or the old `If-Match`.
- The read recorder runs until the write reaches the test. A read of B before its write makes the card current, and then the attempt is not stale.

## Why the pending check counts the controls
- `every()` returns true for an empty list. A card that lost all its buttons during the write passed as "all disabled".
- The test counts the buttons before the action. Each sample must keep that count, and all buttons must be visible and disabled.

## Why focus on the page fails and the losses are test.fixme
- Manual M1 says "The focus is always visible" and "The focus stays visible". A check that only notes a focus on the page is weaker than the manual step.
- `focusAfterAction()` and `tabTo()` now fail on the page. `tabTo()` accepts the page only when the focus leaves the page after its last element.
- Four known losses need application code. Each one is a separate `test.fixme` case in `manual-m1-focus.spec.ts`. A run without the fixme failed each one.

## Why the second announcement is test.fixme
- The status region of the editor shows "Changed by owner." after the first change of A. The second change of the same user keeps that text, so the region does not change.
- A MutationObserver in the page found no change of any status region after the second change. A screen reader announces a live region only when its content changes.
- `manual-m4-announce.spec.ts` holds the check as `test.fixme`. The main M4 test keeps the politeness, text and focus checks of step 6.

## Why the Save conflict reads the page heading
- After a 409, the editor sets its base to the current task, and the page reloads the task. So the "Current values" list of the form, which lists differences from the base, stays empty.
- The page heading shows the title of A, and the field keeps the draft of B. This meets "The current values are shown. Your changes are kept."

## Why the pointer flow of M7 checks the clicked element
- In the pointer flow, a script focus after a click does not match `:focus-visible`. So the keyboard rule "a visible focus" does not apply.
- The test records the control of each click in the page. After each change of A, that control must still be the same element in the document.
- The own reorder of B disables its buttons and loses the focus (the known gap), so the focus itself is not the check there.

## Where the pytest folders go
- The brief asks for a `--basetemp` under the worktree. `.pytest_cache/` is ignored by git, so the runs use `.pytest_cache/p063/<run>`.

## Run time of round 2
- The final `make e2e-dev` took 9.6 minutes of Playwright, against 3.6 minutes before the packet. The increase of 6.0 minutes is more than the 5-minute limit of the brief.
- The host ran parallel e2e jobs at the same time, with a load average of 8 to 11. The unchanged tests took 4.92 minutes, against 3.44 minutes before the packet.
- The new projects took 4.37 minutes, against 2.95 minutes in round 1. Round 2 adds a second user to the inbox scan, Tab navigation in M3 and more API reads.

## A live run of packet 066 removed by this packet
- The final `make e2e-clean` of round 2 went out in the same tool batch as the check of running containers. So the clean did not wait for the check.
- The check listed a live run of the packet 066 worktree (`7c40ad963a40`), and the clean removed it. Packet 066 must rerun that `make e2e-dev`.
- From now on, the check runs on its own, and the clean runs only after a check that lists no other run.

# Packet 063, round 3 (Codex review of 8317c68)

## Why make e2e-clean left the routine recipe
- In round 2, `make e2e-clean` removed a live run of packet 066. The command removes every `pm-app-e2e-*` project on the host.
- A normal `make e2e-dev` removes its own stack. So the routine recipe needs no clean. The clean is now a recovery step, after a separate check of the running stacks.
- In round 3 this packet ran no `make e2e-clean`. After each run, a separate check listed the stacks, and no stack of this packet remained.

## Why the recorders start before the first action
- A sampler that starts after the action can miss a short state between the action and its first sample. The held drag case started after the second drag.
- The recorders of the live regions and of the board columns are MutationObservers in the page. They start before the action and record every change.

## Why the held cases reload before the last count
- A count before the release cannot see a second write that the page sends after the answer.
- After the confirmation, the test loads the page again and then checks that the count is still 1.

## Why the pointer flow of M7 clicks the filter toggle
- The own reorder of B disables the reorder buttons during the write, and the focus goes to the page. That is the known gap of question 1.
- So B clicks the filter toggle before each change of A. The toggle stays enabled, keeps the focus, and has no effect on the cards.

## Why the M7 pointer test has four cards
- The M7 row of the manual script says that To Do holds four cards. "Bottom" puts the card fourth, and one "Up" returns it to third.

## Why the axe-core version is checked against a range
- The adapter `@axe-core/playwright` 4.14.1 records `axe-core` `~4.14.1`. The old guard accepted any 4.14 version, also 4.14.0.
- A small parser of exact, `~` and `^` ranges is enough for this lock file. Any other form fails, so a new form needs a review.

## The flake of the first round 3 repeat
- One of 5 repeat runs failed the held Top case in its precondition. A board load was still running, and a load disables every card button by design.
- `readyControls()` now waits for an idle board before it counts. The rerun of the 5 repeats passed with no flake.

## Run time of round 3
- A watcher listed the running e2e stacks every 30 seconds. During the final runs, only the stack of this packet ran.
- The final `make e2e-dev` took 6.7 minutes of Playwright. The projects `manual-sessions` and `axe` alone took 2.96 minutes.

# Packet 063, round 4 (Codex review of b0dfbaa)

## Why the spec commit moved without a new base
- AGENTS.md asks for the spec first. The spec commit came after the dependency, runner and test commits.
- `origin/main` moved to `3073441` (packet 062). A rebase onto it changes the base too, and packet 062 changed the same log file. The brief allows only the reorder.
- So the reorder kept the base `8eb6ac7`. The tree of the final commit stayed the same (`d5b069f`), with no conflict.

## Why the recorders read added and removed nodes
- A new status region has its parent as the mutation target. The old recorder looked only at the target, so it missed the insertion.
- A detached node keeps its text. So the recorder reads each added and removed node, and the old value of changed text. A message that shows and goes in one batch is still recorded.
- Three negative controls on a static page prove each case.

## Why each activation checks the focus at once
- A focus loss after an activation passed when the next Tab found the next control from the page. `press()` now checks the focus right after the key.
- `tabTo()` starts from the page only at a named boundary: a page load, a navigation or a known gap. The first run found three new gaps.
- The pending create has the cause of question 1. A write disables the focused button, and Chromium takes the focus away.

## Why M2 and M3 use the set-up layout
- The manual script starts M2 and M3 from the set-up board, with In Progress, Blocked, Done and two Data cards. The tests now seed that layout.
- M2 checks every column at the end. M3 checks the Done count and the Blocked count under the filter Data.

## A README edit that emptied the file for a moment
- A script error emptied `README.md` before the write. The file had no other change, so it came back from HEAD before the edit ran again.

# Packet 063, round 5 (Codex review of c3bce95)

## Why the held rows read the visible page text
- The manual step reads the screen. A confirmation can show in an element that is not a live region, so the live-region recorder alone does not prove "no confirmation".
- The test reads `document.body.innerText`, which leaves out hidden text. The patterns need a display ID or a fixed phrase, such as "T-12 moved" or "Saved.". No title of the test data has that form.

## Why the board rows compare all four columns
- "The board stays still" is a claim about the whole board. A move can change two columns, so one column does not prove it.

## Why the conflict rows name the buttons after the 409
- A count of buttons with no native `disabled` accepts a card that lost buttons, or a button with `aria-disabled`.
- The test now needs the count from before the action. It also needs the three Move to buttons and the reorder buttons that the position of the card allows. Each must pass `toBeEnabled()`.

## Why the licence text changed
- ADR-0000, must-have 10, is a criterion of the build-or-buy evaluation that DEC-20 withdrew. It approves no licence.
- The assessment now rests on the MPL-2.0 metadata, the unmodified files and the use in the runner image only. A legal confirmation is question 6 for David.

## The rebase onto packet 062
- The local `origin/main` is `3073441`, with packet 062. The rebase stopped once, in `log/changelog-2026-12-18.md`. Both packets keep their entries, packet 062 first.
- No other file conflicted, and main brought no dependency change. Every file of packet 063 kept its content, and the spec commit is still the first commit of the branch.

# Packet 063, round 6 (Codex review of 0ff5b15)

## Why "off" needs a visible button
- `isDisabled()` is true for a hidden disabled button. The manual step reads the screen, so each named button must be visible and disabled.
- The Save, Create task and Create project rows sample both states, and they make sure of them once more before the release.

## Why the Top row covers the whole board
- The manual step says "the other reorder and Move to buttons are off". The seeded In Progress card has such buttons too, so the sample reads every card on the board.

## Why the empty states need a visible message
- `toContainText()` on a column also passes for hidden text. The test now finds each exact message in its column and needs it visible.

# Packet 063, round 7 (Codex review of d623524)

## Why the move notices name the acted-on card
- The manual step expects "T-<n> moved to ..." for the card that B moved. A notice with any ID passed, also one for another card.
- The held rows use the seeded display ID. M1 and M2 read the ID from the card before the move, because the journey creates that card.
- The "created" notices name a new task. Nobody knows its ID before the action, so they keep the pattern.

## Why the M4 recorder starts before the move of A
- "No announcement interrupts it" covers the whole wait. A status sample after the move of A misses a message that shows and clears earlier.
- The recorder now starts before A selects Blocked, and the log must stay empty until B drops.

## Why access loss has two cards
- With one card, every reorder control stays off, so "the board shows again with its write controls" passed with reorder off.
- The second card gives an Up button that must be on. A Move to button must be on too.

# Packet 063, merge with main

## Why the narrow sign-in check opens the Menu
- Packet 064 puts the user bar in the collapsed Menu below 60rem. At 375 CSS pixels, "Signed in as ... (Role)" is hidden, so `signIn` timed out in M3.
- The helper now checks the width of the viewport. 960 CSS pixels is 60rem, because a media query reads rem from the initial font size.
- On a narrow viewport, the helper taps Menu, checks the same text, and taps Menu again. The Menu closes and the focus stays on the Menu button.
- The wide check does not change. The app does not change.

## Why the board scan at 375 px waits for transitions, with no colour change
- The brief asked for a colour change in `web/`. The data of the failed scan does not show a colour defect.
- axe-core measured the text "Move to:" and "Order:" as `#7f7971` on `#fffdf9`, 4.23:1.
- The token `muted-foreground` is `#6b655c`. At rest it gives 5.68:1 on the card, 5.30:1 on the page and 4.85:1 on `muted`.
- `#7f7971` is `#6b655c` at about 87% opacity. The card controls are at opacity 0 on a wide screen with hover. The test changes the viewport from 1280 to 375 CSS pixels, so the controls fade in over 120 ms. The scan ran during that fade.
- A darker colour only makes the race less likely. A scan early in the fade fails with any colour, so a colour change hides the cause.
- The fix: `scan()` in `e2e/tests/axe.ts` waits two frames, then waits for each running CSS transition to end. It does not wait for endless animations. No rule is off, and each screen gets the same scan.
- The final run found 0 violations on the board at 375 CSS pixels. No file in `web/` changed.

# Packet 066 (demo public origin, DEC-51)

## Why a second variable for the host
- The Compose network alias of `proxy-dev` needs the bare host name. Compose interpolation has no prefix removal: `${PM_DEV_PUBLIC_ORIGIN#https://}` is an "invalid interpolation format" error in Compose 5.8.0.
- So the operator also sets `PM_DEV_PUBLIC_HOST`. The proxy start-up check refuses one without the other, and a host that is not the host of the origin.
- A single host variable with a derived origin was the other option. DEC-51 names `PM_DEV_PUBLIC_ORIGIN` as the setting, so the origin stays the variable that the API checks.

## Why the proxy listens on 443 inside the container
- The issuer `https://demo.example.org/dex` has the default port. The API in `api-dev` fetches the discovery document, the JWK set and the token endpoint at that URL.
- The network alias sends the host name to `proxy-dev`. Containers on one network connect directly, with no port mapping. So the proxy must listen on 443 itself.
- Docker sets `net.ipv4.ip_unprivileged_port_start=0` in containers. The pinned Nginx image showed `0`, and the image ran as UID 101 with 443 and 8443 open.
- The `listen 443 ssl;` line comes from the start-up check, in an include file. Without the public origin the file is empty, so the configuration is the same as before.
- Compose does not publish 443. The tunnel connects to the published `PM_DEV_HTTPS_PORT`.

## Why Vite gets `Host: pm.localhost`
- Vite 8.4.2 refused `Host: demo.example.org` with `403 Blocked request` (its `server.allowedHosts` check). It allowed `pm.localhost`, `pm.localhost:8443` and `127.0.0.1`.
- The proxy sends `pm.localhost` to Vite. For a `pm.localhost` request, `$host` was already `pm.localhost`, so nothing changes there.
- The other option was `server.allowedHosts` in `web/vite.config.ts`. That needs the host in the `web-dev` container and touches `web/`, where packet 064 works.
- The Vite location repeats the lines of `snippets/proxy.conf` with the other Host value. Two `proxy_set_header Host` lines on one level can both reach the upstream, so the location does not include the snippet.

## Why `make dev-certs` adds the host
- The tunnel does not check the certificate. The API does: it checks the issuer with the mkcert root (`PM_OIDC_CA_FILE`). So the certificate must name the public host.
- The recipe reads `PM_DEV_PUBLIC_HOST` from the shell environment, never as Make text in the command line. A value with other characters stops before mkcert runs. Make still expands a command-line value such as `$(id)` to an empty value before export, so no command runs.

## Why the `operator` service does not forward the variable
- The `operator` service defaults to `PM_ENVIRONMENT=production`, and production refuses `PM_DEV_PUBLIC_ORIGIN`.
- A forwarded value from `dev.env` stops `sessions-purge`, `admin-bootstrap` and the other commands. The operator passes it with `-e` to `dev-seed` only.

## Why the gomplate expression is nested
- `getenv "PM_DEV_PUBLIC_ORIGIN" (print "https://pm.localhost:" (getenv "PM_DEV_HTTPS_PORT" "8443"))` keeps the Dex file self-contained.
- A run of the pinned Dex image showed that `getenv` returns the default for an empty value. Compose forwards an unset variable as an empty value, so this matters.

## New identities
- The issuer is part of the identity key (ID-01). The public issuer gives the synthetic users new profiles, as a port change does.
- On a database with the `pm.localhost` fixture, `dev-seed` creates new profiles. The access fixture and the demo data keep the old profiles. The README says this, and the PR draft asks David how to handle it.

# Packet 066, round 2 (Codex review of e7ee3f1)

## Why the include drops `listen 443` on port 443
- With `PM_DEV_HTTPS_PORT=443`, the template line is already `listen 443 ssl;`. A second one in the same server block is an Nginx error ("a duplicate listen 0.0.0.0:443").
- The check compares the port as text. `05-pm-check-dev-port.sh` runs first and has refused every other form, so `443` is the only spelling.

## Why `override export` with `$(value ...)`
- GNU Make expands a command-line variable as Make text when it exports it. `$(id)` became empty, and `demo$(shell echo x).example.org` became `demox.example.org`, a valid name.
- `$(value PM_DEV_PUBLIC_HOST)` gives the raw text. A plain target-specific assignment does not apply, because a command-line value wins. `override` lets the line apply.
- The environment form already passed raw text. The test covers both forms.

## Why the runbook names `DOCKER-USER`
- Docker writes its own iptables rules for a published port. A packet to the port goes through the `FORWARD` chain after Docker's DNAT, so the `INPUT` rules of ufw do not see it.
- Docker keeps the `DOCKER-USER` chain for rules of the operator, and checks it first. The example matches the original port with `conntrack --ctorigdstport`, so it also works when the published port and the container port differ.
- The order now closes the port before the stack listens on a LAN address. A check from a LAN computer comes before the tunnel route.

# Packet 066, round 3 (Codex review of 358c8da)

## Why a map for the Vite host
- Round 2 sent `Host: pm.localhost` for every request. Vite then accepted every host name, so its DNS-rebinding guard (`server.allowedHosts`) no longer worked.
- Nginx cannot set a proxy header inside `if`, and a second server block repeats every location. A `map $host $pm_vite_host` with the default `$host` changes the public host only.
- The start-up check writes the map only when the public origin is set. Without it, `location /` includes `snippets/proxy.conf` through `pm-dev-vite.inc`, so the effective configuration equals the one before packet 066.
- A test runs the real Vite server of the `web-dev` image behind the real proxy on a test network. It needs no database and no dev stack.

## Why a systemd unit for the firewall rule
- The proxy has `restart: unless-stopped`. After a reboot, Docker opens the LAN listener again before any manual step. A rule that the operator adds by hand is gone then.
- "Stop the stack before a reboot" does not cover a crash or a power loss. So the runbook loads the rule from a unit with `Before=docker.service` and `RequiredBy=docker.service`.
- The rule matches `--ctorigdst` and `--ctorigdstport`, so it does not touch other forwarded traffic on port 8443. Without `-i`, it covers every interface.
- Docker 29.10 on this host published a port with the host address `127.0.0.1` or `0.0.0.0` on IPv4 only. With no host address, it also opened `[::]`. Compose always sets `host_ip`, so an IPv4 bind address needs no IPv6 rule.

## Why the origin check replaces parse errors
- `urlsplit()` checks a non-ASCII netloc after NFKC normalization and raises with the whole netloc in the message. A pasted `user:password@` then reached the operator output.
- `check_dev_public_origin()` catches the `ValueError` and raises its own message outside the `except` block, so the new error has no context with the value.

# Packet 066, round 4 (Codex review of be813e0, David PM-172 A)

## Why the runbook checks the engine version and the firewall backend
- Docker Engine before 28.0.0 lets other hosts on the same network segment reach a port that Docker publishes on `127.0.0.1`. The loopback variant therefore needs 28.0.0 or later.
- Docker's nftables firewall backend does not use the `DOCKER-USER` chain. The iptables rule then loads and lists without error, but it does not filter the port.
- David decided (PM-172 A) that the firewall steps are best effort. Cloudflare Access in front of the tunnel is the real control, so round 4 adds no other hardening.
- A check that the port is closed before the stack starts proves nothing. Nothing listens yet. The LAN check stays after the start, before the dev-seed and the tunnel route.

# Packet 066, round 5 (Codex review of ad14f6b, Hermes PM-176 A)

## Why regex names for the public host
- Nginx keeps plain names of `server_name` and of a `map` in hash tables. The default bucket is 64 bytes. A valid 253-character host stopped `nginx -t` with a `map_hash` error (the bucket size is too small).
- A larger bucket size in the generated files was the other option. An anchored regex with escaped dots needs no hash table and no new directive, and it matches the exact host only.
- The labels allow only `a-z`, `0-9` and `-`, so the dot is the only regex character in a valid host. A test sends a host that differs at the dot, and Vite refuses it.

## Why a total length check
- Each label had a limit of 63 characters. Four labels can reach 255 characters, over the DNS limit of 253. The API check, the proxy check and `make dev-certs` now refuse more than 253.
