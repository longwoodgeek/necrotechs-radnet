# ARC 0007 — A1.1 focused qualification

2026-12-08 | TESTED (operator attestation) | TT-0 Uncertified

Founding SysOp #0 reports verified checkout and all 18 focused security generation tests passing in approximately 4.5 seconds on the isolated AWS development checkout ~/radnet-reconciliation-s005.

Expected and operator-confirmed SHA: 41e121d27b5ba62bbb388e8797bf63eae1c5f0b3
Branch: feature/authenticated-sessions (detached test checkout)
Command supplied: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p 'test_security_generation.py' -v

Scope: additive migration, credential preservation, existing/new human and system exclusion, lock/unlock and suspend/resume invalidation, no-op and unrelated updates, credential enrollment/rotation/deletion, recovery, revocation/obscuration, profile/login change, rollback, separate connections, malformed/partial schema, missing trigger/generation and constraints.

Evidence is operator text attestation, not raw log or screenshot. Exact runtime beyond reported precision, separate warning grep and post-test clean-tree output are not supplied. Independent process, mutation, dependency validation/performance review and full regression remain pending. No session issuance or production changes. Prior main post-merge local attestations remain separately outstanding.
