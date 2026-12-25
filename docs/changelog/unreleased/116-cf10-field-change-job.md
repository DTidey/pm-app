### Fixed
- The live outbound queue counts the task IDs of a CF-10 check toward its byte ceiling. A retained 50,000-ID check holds 0.8 MB instead of 5.8 MB, so the pending ceiling now bounds the memory of pending CF-10 checks (packet `116-cf10-field-change-job`).
- A hash or a comparison of a CF-10 check on the live hub takes constant time. A digest of its task IDs stands for them (packet `116-cf10-field-change-job`).
- The option removal route answers `422` for a malformed option ID. An unknown option ID still answers `404` (packet `116-cf10-field-change-job`).
