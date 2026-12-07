# ARC Session 0006 — Interactive Doorbell deadline acceptance

Date: 2026-12-07
Operation Phoenix
Classification: TESTED (regression checkpoint)
Certification: TT-0 Uncertified

## Evidence
- Operator: Founding SysOp Gerry
- Environment: isolated AWS reconciliation checkout ~/radnet-reconciliation-s005
- Branch: integration/pr8-pr9
- Tested commit: c7b0146aca9c55705c7e31499cf2809a0115613b
- Command: python3 -m unittest discover -s tests -v
- Operator screenshot reports 368 tests in 98.931 seconds, OK.
- Operator subsequently confirmed requested verification in chat; raw git output not supplied.
- GitHub branch HEAD independently matched before evidence commit.
- Previous checkpoint: 358 tests; ten additional regressions.
- Session 0005 baseline: 313 tests; cumulative increase of 55.

## Scope
Interactive loopback Doorbell now uses the shared monotonic Session Guard for reads, oversized-input draining and writes. Default idle timeout 300 seconds, configurable absolute lifetime 1800 seconds, existing 20-selection limit. Tests exercise slow input, exact deadline, multi-selection lifetime, oversized drain, expired response, send and receive failures, incomplete input, invalid encoding and invalid configuration.

## Limitations
Socket deadlines do not preempt arbitrary Python computation or storage stalls. Side-file size limits, journal materialization budgets, sustained-load qualification, mutation testing, physical modem qualification and authenticated accounts remain outstanding. No production deployment or main merge authorized.
