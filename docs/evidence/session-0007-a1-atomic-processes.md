# ARC 0007 — A1.2 independent-process proof qualification

2026-12-08 | TESTED | TT-0 Uncertified

Founding SysOp #0 supplied terminal screenshot confirming isolated AWS development checkout ~/radnet-reconciliation-s005 at 84213deb9416b6a9b31ae739210d3726783d90b3, matching expected and independently verified GitHub branch HEAD.

Instrumented command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p 'test_authentication_processes.py' -v

Both tests passed: test_cross_process_lock_unlock_rejects_stale_proof and test_cross_process_rollback_preserves_valid_proof. Ran 2 tests in 6.026 seconds, OK. The screenshot shows both results and matching SHA. No separate warning grep or post-test clean-tree output supplied.

Combined A1.2 qualification: 16/16 across two runs, 20.006 seconds based on reported runtimes. Scope: real scrypt with independently spawned worker, committed lock/unlock invalidation versus rolled-back mutation, fresh proof and database integrity checks. Selected mutation qualification and full regression remain pending. No production changes, session issuance or remote authentication.
