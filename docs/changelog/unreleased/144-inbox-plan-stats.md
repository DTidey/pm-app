### Fixed
- The query-plan test of the notification inbox analyzes every table that the page statement reads. Stale statistics from earlier tests no longer change the plan (packet `144-inbox-plan-stats`).
- The query-plan tests of search analyze every table that their plans read (packet `144-inbox-plan-stats`).
