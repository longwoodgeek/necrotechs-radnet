# ARC Session 0006 — Telnet admission acceptance

Date: 2026-12-07
Operation Phoenix
Classification: TESTED (regression checkpoint)
Certification: TT-0 Uncertified

## Evidence
- Operator: Founding SysOp Gerry
- Environment: isolated AWS reconciliation checkout ~/radnet-reconciliation-s005
- Branch: integration/pr8-pr9
- Tested commit: b477fe8a8064567f47164a34e0611a1d833d2943
- Command: python3 -m unittest discover -s tests -v
- Operator screenshot reports 350 tests in 98.034 seconds, OK.
- Operator subsequently confirmed matching SHA in chat; raw git output was not supplied.
- GitHub branch HEAD independently matched before this evidence commit.
- Previous checkpoint: 344 tests; six additional regressions.
- Session 0005 baseline: 313 tests; cumulative increase of 37.

## Scope
Reserve admission capacity before spawning worker threads. Saturated requests receive a best-effort nonblocking refusal and are closed without creating a worker. Regression coverage includes reservation ordering, refusal cleanup, startup failure, worker completion and cleanup failure.

## Limitations and next work
This is not comprehensive denial-of-service qualification or a controlled performance benchmark. Rejected connection rate, synchronous logging overhead, aggregate application resource budgets, sustained-load testing, and physical modem qualification remain outstanding. Next proposed batch: bounded connection-rate and rejection-log handling, preserving legitimate reconnects and low-bandwidth access. No production deployment or main merge authorized.
