# S003 — Reconciliation batch 8

Ratified 2026-12-03.

- REC-035: Reject oversized commands without executing truncated input.
- REC-036: Bound resources at session admission.
- REC-037: Encoding-aware editing and malformed-input handling.
- REC-038: Explicit journal transaction ownership; caller-owned transactions must not be committed by append.
- REC-039: Explicit unauthenticated information-access policy; restricted information withheld by default.

Integration sequence: preserve v0.8C3A baseline; reconcile PR9; integrate PR8; implement ratified safeguards; independently validate; present acceptance evidence. Phoenix C3B remains held. Static review of PR8 head 25f6156121f0438a50ef446ab44eae5ee9440f5a tests/test_telnet_listener.py (27 tests), radnet/telnet.py and radnet/core.py. Exact limits, API and access rules pending. No application changes, tests executed, integration branch creation, merge or deployment in this checkpoint.
