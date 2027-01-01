### Changed

- The `CI` workflow runs its work in parallel jobs (packet `169-ci-test-shards`): `checks` (PR validator, lint and security), `pytest` in four shards, and `web`. The required check `test` is now a summary job. It fails unless every other job passed. The full suite still runs on every pull request and every push to `main`.

### Added

- `make test-shard SHARD=I SHARDS=N` runs one pytest shard and lists the 25 slowest tests (packet `169-ci-test-shards`). `.github/scripts/test_shards.py` splits the test files by file with the timing table `.github/scripts/shard_timings.json`.
