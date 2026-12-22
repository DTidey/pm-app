### Added
- The task page has a Discussion section after the description and before the activity, build packet I3-07 of spec 065 (packet `082-comments-screen`):
  - comments oldest first, with "Load more comments", the author, the time and the "Edited" marker
  - Contributors and administrators add comments on a task that is not archived, with a counter for the 10,000-character limit
  - the author edits their own comment. A stale edit keeps the text and shows the current text
  - administrators hide and unhide comments. They see the retained body with the moderation actor and time
  - an ordinary reader sees a placeholder for a hidden comment, never its body
  - each refusal of the API shows its own message, and the unsaved text stays.
- The Discussion section follows the purge of packet 077. It loads only after the live subscription of the task is confirmed, and a purge drops the shown comments at once. Drafts stay during a refetch and leave with a page purge or the end of the session (packet `082-comments-screen`).
- The browser smoke test has the comment journey of each role, and the e2e stack turns on the comment routes (packet `082-comments-screen`).
