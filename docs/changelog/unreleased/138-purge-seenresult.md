### Fixed
- After a purge, the team board no longer keeps the last purged board answer and field list in memory until the reload answers (AC-29). The AT-107.17 check directly after the purge is now a normal test (packet `138-purge-seenresult`).
