### Changed
- The CF-10 field change job writes the activity entries of all changed tasks with one statement, not one statement for each task. The job transaction is shorter, so edits of the affected tasks wait less. The values, the activity entries and the live event do not change (packet `114-cf10-field-change-job`).
