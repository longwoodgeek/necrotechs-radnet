# ARC Session 0006 — Telnet resource protection acceptance

Date: 2026-12-07
Operation Phoenix
Classification: TESTED (software regression checkpoint)
Certification: TT-0 Uncertified

## Evidence
- Operator: Founding SysOp Gerry
- Environment: isolated AWS reconciliation checkout ~/radnet-reconciliation-s005
- Branch: integration/pr8-pr9
- Tested commit: 7db921772c3c1aca6f8211736e65f7dbafdccde2
- Command: python3 -m unittest discover -s tests -v
- Operator screenshot: Ran 331 tests in 95.107s; OK.
- Operator subsequently confirmed requested HEAD and clean working tree verification in chat; raw verification output was not supplied.
- Prior checkpoint: 325 tests in 95.721s. Six additional tests; elapsed time difference is not a controlled benchmark.

## Scope
Shared monotonic socket deadline in Telnet, default 300-second idle timeout and 3600-second absolute lifetime, configurable CLI lifetime, oversized input disconnect, strict input decoding, bounded pending input, bounded busy response, validated server configuration, and existing modem negotiation regression coverage.

## Outstanding
Physical LFD3K-SM hardware qualification, database and page generation resource budgets, admission/thread resource bounds, and comprehensive security qualification. Socket timeouts alone do not bound application computation. No production deployment or main merge authorized.
