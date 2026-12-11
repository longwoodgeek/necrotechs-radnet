# ARC 0008 — A2.13.4 NASCAR concurrency focused evidence

2026-12-11 | TESTED (focused result and post-run checks observed) | TT-0 Uncertified

Founding SysOp #0 supplied AWS terminal screenshot from ~/radnet-reconciliation-s005 showing Ran 14 tests in 12.951s; OK. grep -nE 'ResourceWarning|Exception ignored' /tmp/a2-nascar-focused.log produced no matches. Post-run git rev-parse HEAD returned be9c39548ce1335311afbd2dff858c4dddae8743; git status --short produced no output. Invocation and individual test names not visible in screenshot; prescribed instrumented invocation was python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p test_authorization_concurrency.py -v with pipefail and tee. Instrumentation not independently observed. Screenshot observed in conversation, not archived in repository.

Fourteen authored cases at tested revision cover competing revocation, denial, disconnect, account lock, expiry and session replacement after capture; simultaneous duplicate and distinct operations; revocation and disconnect competing after admission; database contention; injected precommit and postcommit acknowledgement faults; silently skipped audit insertion rollback. All discovered tests passed in aggregate. The execution engine now verifies required audit insertion rowcount. Controlled fault injection is not proof of physical crash durability or exhaustive race freedom.

Prior full regression 528; additional focused suites 24 storage, 13 session boundary, 24 execution and 14 NASCAR. Expected combined count 603; not yet run together. 103 new A2 focused cases including the original 28 evaluator cases. Original 24 execution tests must be rerun at current revision after audit rowcount change. Next: related execution regression, selected mutation qualification for new safeguards, then T4 full instrumented regression. Existing historical session mutation rerun 9/9 is separately recorded; no new mutant kills claimed here. No production activation, main merge or First Contact changes.

Operator celebration: "We are doing better than Peppermint Patty at a True/False!" The Network Remembers. VROOM. HONK!

## T2 execution regression supplement — December 11, 2026

Operator screenshot shows Ran 24 tests in 20.985s; OK, grep -nE 'ResourceWarning|Exception ignored' /tmp/a2-execution-regression.log with no matches, HEAD be9c39548ce1335311afbd2dff858c4dddae8743 and empty git status --short. Prescribed instrumented invocation not visible. Original execution suite 24/24 at 20.885s; rerun 24/24 at 20.985s after required audit rowcount safeguard. No controlled benchmark claim. Next selected execution mutation qualification, then full regression expected 603. No operational changes. Screenshot not archived here.
