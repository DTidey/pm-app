### Removed
- The unused function `run_notification_purge()` and its test `test_failed_run_logs_class_only`. The hourly timer runs the notification purge through `_run_purge()` (DEC-50.11, packet `069-remove-notification-purge`).
