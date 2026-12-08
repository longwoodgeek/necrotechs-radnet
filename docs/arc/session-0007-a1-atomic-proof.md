# ARC 0007 — A1.2 atomic local authentication proof

2026-12-08 | IMPLEMENTED, execution qualification pending | TT-0 Uncertified

Following A1.1 hardened generation 23/23 operator-attested qualification, implement trusted-local proof only. No terminal integration, session issuance, remote password input or authorization.

## Implementation
Shared credential record validation extracted in radnet/credentials.py (f412ccc24f3149c14b286fae2f12e66aafa85131), preserving existing verify and password replacement policy. radnet/authentication.py (b36113010779828a9ba143342b033c9fc8e8abe2) reads eligible credential and generation in one read transaction, releases it before real scrypt, then rechecks full credential and generation in BEGIN IMMEDIATE. Return an internal frozen station/member/generation snapshot only after successful transaction completion. Deny if a caller already owns a transaction. Generation omitted from repr. The result is not a bearer token, cannot grant authority, and is not an accepted public session input. Future session admission must bind a server-owned context and revalidate at admission; never accept user-supplied proof objects. An account change after proof commit can invalidate the snapshot before the caller uses it.

## Qualification
tests/test_authentication.py (4c5c7ceb145ffd9a98e8a39b317ffd2850aed7ff): 14 focused tests, including real scrypt and deterministic interleaving through a separate registry connection, lock/unlock and suspend/resume ABA, rotation, recovery, revocation, unrelated change, rollback, schema damage, malformed/missing/ineligible identity, transaction ownership, database error, and proof representation. Interleaving tests are not yet independent-process concurrency qualification. Expected full suite 464 tests (450 + 14), not measured. Prior 446 full regression predates dependency hardening. Independent-process proof qualification, selected mutation audit, full regression, scaling review, restore coordination, and bounded session registry remain pending. Existing credential and recovery behavior must be requalified by full regression.

No main merge or production deployment.
