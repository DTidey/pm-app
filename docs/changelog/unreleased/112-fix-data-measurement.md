### Added
- The Increment 3 small fixture for the tests (packet `112-fix-data-measurement`):
  - custom fields of all nine types in both tiers, with a retired and a restored field
  - values at the CF-11 limits, comments and operational tasks on the team boards.
- `make measure-fields` measures the board reads with custom field sorts and filters on FIX-02. It also measures the CF-10 job lock time and the grouped job event check (packet `112-fix-data-measurement`).

### Changed
- `fixture-scale` also loads custom field data (packet `112-fix-data-measurement`):
  - 50 organisation task fields and 30 project custom fields on the largest board
  - one select field with 100 options, and values on the tasks
  - the generator version is 5.
- The 21 people of the person-field fixture (N-021) move to the operator package, with fixed IDs (packet `112-fix-data-measurement`).
