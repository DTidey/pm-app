### Added
- Status and comment notifications, build packet I3-08 of spec 065 (packet `088-status-comment-notifications`):
  - a workflow-state change and a new comment notify the current eligible assignees, minus the actor (NT-01, DEC-42.3)
  - a comment edit, hide or unhide notifies nobody, and no notification holds comment text (NT-02)
  - each new row updates the inbox and the unread count live (RT-04)
  - the inbox shows "moved T-1042 to Blocked" and "commented on T-1042", with the destination state of the event.

### Fixed
- An inbox now gets a live refetch when a project move makes one of its tasks unreadable (AC-29 rule 2, packet `088-status-comment-notifications`).
