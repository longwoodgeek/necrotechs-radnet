# ARC 0007 — A1.3 capacity and concurrent admission qualification

2026-12-08 | TESTED | TT-0 Uncertified

Founding SysOp #0 supplied terminal screenshot from isolated AWS development checkout ~/radnet-reconciliation-s005. Expected and observed SHA: e1f5d2dbc5a24c6f1358d6808a39ec058df0ef78; GitHub branch HEAD independently verified.

Instrumented command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p 'test_sessions_capacity.py' -v

All five named tests passed in 28.698 seconds, OK. Coverage: full 32/33 process capacity boundary; simultaneous final member slot and final process slot using threads and coordinated proof; independent station capacity with synthetic same-UUID imported identity fixture; registry closure during pending proof. Actual federation and same-station multi-process admission are not implemented or qualified. No separate warning grep or clean-tree output supplied. Screenshot also shows previous checkout HEAD matching prior focused-test expected SHA, but not prior test output.

Combined A1.3 focused and capacity results: 25/25 across two runs, 55.460 seconds. Expected full suite 491. Further lifecycle, mutation, scaling, restore and full regression qualification pending. No production changes or remote authentication.
