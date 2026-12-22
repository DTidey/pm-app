### Fixed

- After a sign-out, an account switch or a session expiry, the web client deletes the Cache Storage before it renders anything (packet `073-cache-storage-first-render`, AC-29 rule 7, AT-108.1, AT-108.35, AT-108.37, AT-108.39).
- An API answer that comes while that purge runs waits for it, so no data of the old session shows.
- From the session end until the next view shows, the screen of the old session is inert. No user action, live event or storage write of the old session gets through.

### Changed

- The signed-in view now hides right after the purge, not in the same task as the session end. Content already shown stays until then (AC-29 rule 9).
- The packet 071 Cache Storage checks are normal tests. Their expected-fail marks are gone.
