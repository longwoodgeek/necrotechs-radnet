# ARC 0007 — A1.3 focused session registry qualification

2026-12-08 | TESTED (operator attestation) | TT-0 Uncertified

Founding SysOp #0 reports 20/20 focused session registry tests passed in 26.762 seconds on the isolated AWS development checkout ~/radnet-reconciliation-s005.

Expected SHA: 4b62b06a94b87e31a0d10d4278c419fa2978638b. GitHub branch HEAD independently verified. Local SHA, raw log, separate warning grep and post-test clean-tree output not supplied for this run.

Supplied command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p 'test_sessions.py' -v

Scope: four-session limit, individual logout, wrong context, duplicate context, disconnect, idle and absolute expiry, renewal, security generation invalidation, password rotation, explicit prune, failed login cleanup, system exclusion, stale proof at admission, disconnect during proof, database failure, restart, duplicate local registry and reduced process capacity/configuration checks.

Full suite expected 486, not yet measured. Full 32/33 boundary, independent station isolation, concurrent admission, further lifecycle tests, mutation and full regression remain pending. Cross-process admission, restore coordination and transport integration remain separate gates. No production changes.
