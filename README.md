# pm-app

The requirements, architecture and decision records for the internal project and portfolio management service: Kanban boards plus portfolio reporting, with configurable fields and live updates.

The service is not built yet. This repository holds the document set that the build starts from.

## Contents

| Path | Contents |
|---|---|
| `docs/requirements/00-overview.md` | Scope, document map, status legend, glossary and references. Start here |
| `docs/requirements/01-work-management.md` | Projects, tasks, boards, custom fields, live updates |
| `docs/requirements/02-reporting.md` | Dashboards, metrics, reports, PDF and CSV exports |
| `docs/requirements/03-access-control.md` | The permission catalogue and the access tests |
| `docs/requirements/04-non-functional-and-operations.md` | Okta, sessions, targets, recovery, accessibility |
| `docs/ARCHITECTURE.md` | Architecture (FastAPI, React, PostgreSQL) |
| `docs/adr/` | Architecture decision records |
| `docs/requirements/06-delivery-and-acceptance.md` | Increments, gates, acceptance tests, fixtures |
| `docs/requirements/07-decision-register.md` | Decisions, open items, accepted risks, review record |
| `docs/reviews/` | The independent review, the re-check, and their triage |
| `docs/STE-CHECKLIST.md` | Wording points from the language pass that need a decision |
| `history/source/` | The original architecture (v0.1) and specification (v1.11) |

There is no `05` document. The architecture fills that place.

## Status markers

Each requirement has a status:

- **C**: confirmed by the service product owner.
- **P**: a proposal for review.
- **O**: open.

The decision register (07) records every decision and the rule that it replaces.

## Conventions

- The documents use CRLF line endings. `.gitattributes` keeps them unchanged.
- The documents use STE-based (advisory) wording. They are not STE-compliant.
- Commit messages follow Conventional Commits 1.0.0.
