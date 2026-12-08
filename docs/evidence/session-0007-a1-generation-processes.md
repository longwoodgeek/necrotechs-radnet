# ARC 0007 — A1.1 independent-process qualification

2026-12-08 | TESTED (operator attestation) | TT-0 Uncertified

Founding SysOp #0 reports the independent-process test passed in approximately 1.5 seconds on the isolated AWS development checkout. Expected SHA bf247e59e53ad3ef18720eeaa8f4e4c8ef245eb5; branch HEAD independently verified in GitHub. Operator did not separately attest the local SHA for this run, raw log, resource-warning grep or clean working tree.

Supplied command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p 'test_security_generation_processes.py' -v

Scope: spawned worker and independent parent registry connection, committed lock/unlock generation changes, no old-generation resurrection, uncommitted generation invisible to parent, rollback preserves committed generation, integrity check. Combined focused and process tests reported 19/19, approximately 6 seconds across two invocations; not a full-suite result. Mutation qualification, full regression and remaining design review pending. No production changes.
