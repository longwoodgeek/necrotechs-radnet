# ARC 0007 — A1.2 atomic authentication proof focused qualification

2026-12-08 | TESTED (operator attestation and checkout screenshot) | TT-0 Uncertified

Founding SysOp #0 reports 14/14 focused tests passed in 13.98 seconds on isolated AWS development checkout ~/radnet-reconciliation-s005. Terminal screenshot confirms detached HEAD b4d64ea899b2d6b0be6b220a74e088917288daf3, matching expected and independently verified GitHub branch HEAD. Screenshot establishes checkout identity; test count/runtime are operator-attested, not visible in screenshot.

Supplied command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p 'test_authentication.py' -v

Scope: real scrypt, valid/invalid proof, eligibility, lock/unlock and suspend/resume ABA, rotation, recovery, revocation, unrelated account changes, rollback, schema damage, missing extension, caller transaction ownership, database errors, proof representation. Deterministic separate-connection interleaving is not independent-process proof qualification.

Separate warning grep and post-test clean-tree output not supplied. Expected full suite 464 tests, not executed. Independent-process qualification, selected mutation audit, full regression, scaling, restore coordination and session admission remain pending. No remote authentication, main merge or production changes.
