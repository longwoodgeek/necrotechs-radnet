# ARC 0008 — A2 session historical regression, first component

2026-12-10 | TESTED | TT-0 Uncertified

Operator screenshot from AWS checkout ~/radnet-reconciliation-s005 shows Ran 29 tests in 42.081s; OK, warning grep ResourceWarning|Exception ignored on /tmp/a2-session-regression.log with no output, HEAD 7801c65c60e79b877be7022c4672f1333d7c2af2, git status --short empty. Invocation not visible; prescribed instrumented command in conversation. Screenshot not archived here.

Repository readback at exact tested SHA confirms tests/test_sessions.py contains 29 test methods and tests/test_sessions_capacity.py contains five, explaining historical 34 count. The latter five remain to rerun; test_session_guard.py separately contains nine tests. Historical selected session mutation runner tools/session_mutation_audit.py contains nine cases and remains pending rerun. No missing tests inferred from 29 result. T2 historical session qualification partial pending remaining capacity cases. Prior 13 new boundary tests separately passed; no combined 565 run yet. No production changes.

Next: run test_sessions_capacity.py, test_session_guard.py and selected historical session mutation audit at same checkout, preserve logs, warning checks, SHA and cleanliness. The Network Remembers. HONK!

## December 11 operator attestation

Founding SysOp reported that both requested remaining suites passed, noting the first took longer. Expected discovery counts verified in repository at 7801c65c60e79b877be7022c4672f1333d7c2af2: test_sessions_capacity.py five, test_session_guard.py nine. This is operator-reported success, not independently observed terminal output; exact observed counts, runtimes, invocation, warning scan, post-run SHA and cleanliness for these two runs remain unconfirmed. Do not invent timing or claim full formal qualification. Together with 29 historical and 13 new boundary tests, 56 session-related cases are reported passing across focused runs, not a combined regression. Historical nine selected session mutations remain pending rerun. No operational changes.

## December 11 historical mutation requalification and post-run supplement

Founding SysOp #0 supplied terminal screenshot from AWS ~/radnet-reconciliation-s005. grep -nE 'ResourceWarning|Exception ignored' on /tmp/a2-capacity-regression.log and /tmp/a2-guard-regression.log produced no matches. Checkout SHA 7801c65c60e79b877be7022c4672f1333d7c2af2 and empty git status --short confirmed before mutation audit and after. Capacity and guard suite result counts/runtimes and invocation remain operator-attested or expected from source, not directly visible in screenshot.

Observed set -o pipefail; python3 tools/session_mutation_audit.py 2>&1 | tee /tmp/a2-session-mutation-rerun.log. Audit source exact SHA above. All nine historical selected cases KILLED: member capacity, process capacity, logout ownership, idle boundary, generation validation, admission freshness, handle collision, pending member reservation, pending process reservation. Selected mutants killed: 9/9. No survivors or invalid cases displayed. Runtime and mutation-log warning scan not shown. This is repeat qualification, not nine new historical cases; cumulative original campaign tally remains 53, with nine additional successful repeat executions (62 recorded kills including repeats). Screenshot observed in conversation, not archived here.

Gate: historical session related suites reported passing (29+5+9) and 13 new focused cases observed passing; selected historical mutation rerun passed. Proceed to isolated atomic protected-operation engineering under previously ratified D1-D4. Full combined regression at new revision and concurrency/atomicity qualification remain pending. No production activation, main merge or First Contact changes. TT-0 Uncertified.
