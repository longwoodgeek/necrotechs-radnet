# S003 — Reconciliation decision batches 3 and 4

Ratified 2026-12-03 by founding SysOp. Addendum to G11; no implementation or independent validation yet.

- REC-013: Visible degraded journal state, preserve damaged records, restrict writes pending integrity review. Operator explicitly requires prompting for alternative storage to preserve materials rather than continuing to use degraded media. Prefer a separate physical device; distinguish logical corruption from confirmed media failure. Recovery procedure, destination validation and restoration authorization remain to be designed.
- REC-014: Locate newly posted messages by event ID, not last-page assumption under concurrent writes.
- REC-015: Register bounded-memory pagination for future optimization; benchmark first; not an immediate PR acceptance prerequisite.
- Captain's Log: Accept Unicode compatibility and case-insensitive SQLite sidecar export guard; retain fail-closed integrity behavior.
- REC-016: Separate evidence classes and runs; prohibit misleading aggregate measurements.
- REC-017: Validate imported evidence before statistics (schema, timing, payload sizes, acknowledgement values).
- REC-018: Detect incomplete evidence packages and preserve them for investigation.
- Evidence classification: SIMULATED, MEASURED, UNKNOWN, independent of verification status. Initially scoped to LinkProbe; wider adoption proposed only.

S003 opening verified G12 54f96ad7df0b0cef993f9dd2210e4726751fac70, v0.8C3A 8ec861a4b2e56c83c9bd6aba44e14e2518bf0f84, PR9 b36f682ab5b3013d67dfdcbd6430c23f310c744c and PR8 25f6156121f0438a50ef446ab44eae5ee9440f5a. Both PRs open. Static review of board/log diffs and full LinkProbe source; no reproduced failures or tests. Exact evidence schema and recovery workflow pending. No merge or deployment.
