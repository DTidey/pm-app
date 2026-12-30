### Added

- `PUT /api/v1/projects/{project_id}/rag` with `If-Match`: the owner and administrators set the manual RAG rating (packet `154-rag-rating`).
  - The rating is Red, Amber, Green or Not rated. A reason of at most 500 characters is required.
  - Completed and Cancelled projects accept a change. An archived project refuses it.
  - Each change raises the project revision, writes one `project.rag_changed` history entry and the outbox event `project.changed {change: detail}`.
  - A RAG change never changes access. It takes the shared lock and never bumps the disclosure revision.
- `POST /api/v1/projects` accepts an optional first rating with its reason. Without one, a new project is Not rated (packet `154-rag-rating`).
- Every project answer holds `rag`, the current rating with its reason, date and setter (packet `154-rag-rating`).
- `GET /api/v1/projects/{project_id}/history`: the project history, newest first, in pages of 50, for the current owner and administrators only (packet `154-rag-rating`).
- The project page shows the RAG rating with its text and a colour (packet `154-rag-rating`).
  - The owner and administrators get a change Dialog and the paged project history.
  - Create project offers an optional rating.
- Migration `0017`: the RAG columns of `project`, the checks `ck_project_rag`, `ck_project_rag_reason` and `ck_project_rag_entry`, and the history action `project.rag_changed` (packet `154-rag-rating`).
