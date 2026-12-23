### Added
- Person field values on tasks and the people search, build packet I3-13 of spec 065 (packet `094-person-fields-api`):
  - a person value is an array of distinct user IDs: one for a single field, at most 20 for a multiple field, with no truncation
  - a new selection must name an enabled user. A stored person who is suspended later stays and shows as inactive
  - `people` in each field of the task detail, with the current name and `active`
  - `GET /api/v1/people`: 20 enabled people for each page, with the user ID, the name and the team names only, for an actor who can edit the named person field on the named task or create a task in the named project
  - the dedicated person-field test fixture with 21 enabled people (N-021).

### Removed
- The answer `422 person_values_not_available` of packet 086 (packet `094-person-fields-api`).
