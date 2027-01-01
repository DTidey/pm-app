## Summary

Spec: `docs/specs/168-custom-values.md`

This packet is build packet I4-15b of `docs/specs/147-increment-4-design.md` (DEC-62.18). It adds custom field values on projects and risks/issues, over the field model of Increment 3.

- Migration `0023`: `project.custom_values` and `risk_issue.custom_values` (`JSONB NOT NULL DEFAULT '{}'`), the GIN indexes and the actions `project.custom_values_changed` and `risk_issue.custom_values_changed`.
- The project create and `PATCH`, the risk/issue create and the risk/issue managed edit take `custom_values`. One record adapter for each record type shares the registry, the limits and the key checks of the task values.
- CF-05 "required when created" applies at create and at the next ordinary edit. It never blocks archive, restore, access, ownership, RAG or PUB-01 routes.
- Every project and risk/issue read holds the readable values. A Portfolio viewer gets no "Contributors only" field (AC-25 rule 10). The risk/issue answer embeds the label, type and option labels (Decision 17 A).
- One history entry for each changed value (CF-12), rendered in the web history through new contracts.
- The CF-10 job maps project and risk/issue values, with one history entry for each changed record.
- The project page and the risk/issue detail show and edit the values through `FieldEditor.tsx`.

## Changes

- API:
  - `api/src/pm/db/migrations/versions/0023_record_custom_values.py` and the ORM columns and indexes in `projects/models.py` and `risks_issues/models.py`.
  - New `api/src/pm/modules/fields/record_values.py`: the record adapters, CF-05, the history entries, the value response and the history display data.
  - New `api/src/pm/modules/fields/record_apply.py`: the CF-10 rows, update and events of project and risk/issue fields. `apply.py` dispatches to it.
  - `fields/reading.py`: `readable_fields()`. `fields/task_values.py`: a record type and a column argument with task defaults. `fields/changes.py` and `common/problems.py`: the `record_type_not_available` gate is removed.
  - `fields/schemas.py`: `RecordFieldValue` and `CustomValueChange`. `activity/`: the two actions and `record_owner_activities()`.
  - `projects/`: `custom_values` in the schemas, the reads, the create, the `PATCH` and the history reader.
  - `risks_issues/`: `custom_values` in the schemas, the reads, the create, the managed edit and the history reader. The route refuses text fields with values as a mixed body.
- Web:
  - New: `RecordFields.tsx`, `ProjectFieldValues.tsx`, `RiskIssueFieldValues.tsx` and `valueHistory.ts`.
  - `ProjectOverview.tsx`: one component and one import. `RiskIssueDetail.tsx` and `RiskIssueRegister.tsx`: the field section and its write.
  - `projectsApi.ts`, `riskIssuesApi.ts` and `peopleApi.ts`: additive types and the picker records of AC-26 rule 8.
  - `historyContract.ts` and `ProjectHistory.tsx`: the two new entry contracts and their text.
- Tests: `api/tests/test_record_values_api.py`, `test_record_values_catalogue.py`, `test_record_values_job.py`, `test_record_values_migration.py`, `web/src/RecordFields.test.tsx`, `web/src/valueHistory.test.tsx`, `web/src/RiskIssueFieldSwitch.test.tsx`, new cases in `historyContract.test.tsx`, and `e2e/tests/record-values.spec.ts` with its project entry in `playwright.config.ts`. Pinned answer keys and the Alembic head assertions are updated.
- Docs: the spec, the test plan, the changelog fragment, the log and this draft.

## Tests

- [x] AC1: Migration `0023` adds both columns with their GIN indexes and the two actions. The downgrade keeps history rows (NOT VALID). The runtime privileges stay exact. One Alembic head.
- [x] AC2: A project and a risk/issue take the values of their own fields only, with the limits of the nine types. An unknown, retired or foreign key is refused. One refused value changes nothing.
- [x] AC3: CF-05 refuses a create and the next ordinary edit without a required value, with the key. Archive, restore, RAG, visibility, grants, ownership, progress update and risk/issue corrections and withdrawals succeed.
- [x] AC4: Only the owner with the Contributor role and administrators set values, on a project that is not archived. A non-owner Contributor, the responsible person and a Portfolio viewer get `403`.
- [x] AC5: A Portfolio viewer reads no "Contributors only" field in any project or risk/issue read, and no task field. The risk/issue answer embeds the label, type and option labels. A request that names a hidden key gets the answer of an unknown key.
- [x] AC6: Each changed value writes one history entry with the key, before, after, actor and time. Long text has no text. The web contracts render valid entries and fall back on malformed ones.
- [x] AC7: A value change writes one `project.changed` row that names the keys and no value. A viewer gets no event for a "Contributors only" change alone.
- [x] AC8: The project page and the risk/issue detail show the values and let the owner edit them through `FieldEditor.tsx`. A Playwright test runs both with axe scans.
- [x] AC9: The CF-10 job maps project and risk/issue values, with one revision step, one history entry and one `project.changed` row for each project. A project custom field of an archived project is not changed.

AT cases: the test plan maps the I4-15b child cases of `docs/acceptance/increment-4-catalogue.md` (AT-38, AT-54 to AT-58, AT-60, AT-74, AT-76, AT-77, AT-85 and AT-120.213) to tests.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- The value writes reuse `project.update` and `risk_issue.write`. The authority check runs before any key check.
- `readable_fields()` removes "Contributors only" fields for a Portfolio viewer from every project and risk/issue read. The outbox rows hold field keys only.
- No new dependency.

## Items for the approver

- Migration `0023` adds two columns and two GIN indexes with a constant default, so no table rewrite. A schema downgrade drops the values (spec 147 section i: image rollbacks only). The rollback floor of I4-15b starts with the first stored value.
- Decision 9 (DEC-62.9): the shared limit of 30 project custom fields over tasks and risks/issues was already on main (packet 163, `in_limit_set()`). This packet does not change it.
- P statement changed in the packet spec: the project `PATCH` takes `custom_values`, as spec 147 section a says. The packet 150 docstring said that custom values have their own route.
- Until I4-16b, the project and risk/issue create forms have no field controls. A required organisation field then blocks a create from the web. The API accepts the values.
- The task history keeps one entry for each key scope. The new histories write one entry for each changed field.

## Open risks

- Known limit for I4-16b: the field section saves one key for each save. CF-05 checks every required field after the write.
  - A record that misses two or more required values therefore cannot be repaired from the web.
  - The API accepts one `PATCH` with all the values.
- The `at108` Dex sign-in tests fail now and then in the full e2e run (the packet 165 log records the same). The Checks section gives each result.

## Not in this PR (Follow-ups)

- I4-16a: the "Contributors only" purge and the live refetch for project and risk/issue fields.
- I4-16b: the admin field screens for the new record types and the `ProjectFields.tsx` risk/issue list. Also the field controls of the create forms.
- I4-12c: the LIF-03 suite, with the value rows of projects and risks/issues.
- `web/src/api.ts` still lists `record_type_not_available`. No route sends it now. A later clean-up can remove it.
- ARCHITECTURE.md (not changed here, as the brief asks): record migration `0023` and the two new actions. Also record the value fields of the project and risk/issue routes. Section 5.2 and the errors row still name `record_type_not_available`, which no route sends now.
- No change to the requirement documents, the register, the ADRs or spec 147 is needed.

## Checks

The checks ran on `0149fae5`. The next commit changes only this draft and the packet log, so the code checks still hold. `validate_pr.py` and `make changelog-check` ran again on the new tip.

- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 make test` (full): pytest 6,441 passed with no failure. Vitest 2,217 tests in 97 files pass. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security`: Bandit reports no issue. pip-audit and npm audit in `web/` and `e2e/` report no vulnerability.
- [x] `UV_NO_SYNC=1 make changelog-check`: 23 fragment files and the Unreleased section pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev` (full): 162 passed, 1 failed. `record-values.spec.ts` passed, and its 3 axe-core scans report 0 violations.
  - The failure is `at108-account-switch-gap.spec.ts:165` at its Dex sign-in step.
  - The same test alone (`--project=at108 -g "no frame of a background tab"`) gave 38 passed with its dependencies.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `b5d2796f`, head `HEAD`) prints "PR validation passed."
