### Changed
- The API test PostgreSQL keeps its data on a tmpfs and runs without durability. A test session writes almost nothing to the host disk (packet `108-test-db-writes`).
- The E2E test database runs with the same non-durable server options (packet `108-test-db-writes`).
