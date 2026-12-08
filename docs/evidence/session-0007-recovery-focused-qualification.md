# ARC 0007 — Local recovery focused qualification

2026-12-08 | Operation Phoenix | TESTED (focused scope, operator screenshot) | TT-0 Uncertified

AWS isolated checkout: ~/radnet-reconciliation-s005, integration/pr8-pr9.
Expected test source SHA: 06465140cdb26a98a0b97eafd7e12b870dc8fc77; GitHub HEAD independently matched before this evidence commit. Operator screenshot shows 18 tests in 27.610 seconds, OK, following focused test_recovery.py instructions. Screenshot does not show local HEAD; exact local SHA attestation remains pending.

Recovery engine introduced at 05efffa9b469efe6d4cfce64c703a9c822b53322.
Covered: issuance and digest-only logical storage, wrong password and wrong account, malformed codes, same-code and different-code replay, deterministic overlapping different-key recovery via separate database connections, reissuance and password rotation, revocation, lock/suspension, system identity exclusion, invalid replacement password, issuance and recovery rollback, reopening and identity/recognition preservation.

Previously accepted full regression 400/400; seven new lifecycle tests passed; 18 new recovery tests passed. Prospective combined regression 425, not yet run as one suite.

Limits: overlapping-operation simulation does not establish separate-process concurrency; logical table inspection does not establish forensic erasure from database/WAL or memory; no remote recovery/authentication endpoint or privilege grants. No production changes or main merge authorized.

Next: genuinely independent processes with a rendezvous after each real password derivation, before either enters the recovery write transaction; require exactly one committed recovery for both same-key and different-key cases. Then selected mutation qualification, full regression and resource audit.
