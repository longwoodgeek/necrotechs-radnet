# ARC 0007 — Independent-process recovery qualification

2026-12-08 | Operation Phoenix | TESTED (selected scope) | TT-0 Uncertified

AWS isolated development checkout ~/radnet-reconciliation-s005, integration/pr8-pr9.
Expected tested SHA 7366ba7dd4594ebc81022e854105b5ba23c15c8d independently matched GitHub HEAD before this evidence commit. SysOp reports SHA confirmation before firing tests; screenshot shows 2 tests in 5.732 seconds, OK. Screenshot does not itself display SHA; confirmation is operator-attested. Earlier focused recovery run at expected 06465140cdb26a98a0b97eafd7e12b870dc8fc77 reported 18/18 in 27.610 seconds.

tests/test_recovery_processes.py uses two spawned processes with separate SQLite connections and real scrypt derivations, synchronized after derivation and before the write transaction. Same-key and different-key races both passed: exactly one recovery succeeds, losing and original passwords rejected, winning password accepted, all codes invalidated, exactly one recovery audit event, identity unchanged, SQLite integrity check OK.

Cumulative recovery focused qualification 20/20; Session 0007 added tests passing 27/27; prospective full regression 427, not yet run together. Selected races do not establish exhaustive concurrency or sustained load guarantees. Cross-process memory usage not measured. No network authentication, remote writes, production changes or main merge authorized.

Next: selected recovery mutation qualification (including independent defenses against stale credentials and stale batches), full 427-test regression and resource-warning audit.
