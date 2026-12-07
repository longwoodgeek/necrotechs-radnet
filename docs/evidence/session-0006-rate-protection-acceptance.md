# ARC Session 0006 — Connection rate and refusal logging acceptance

Date: 2026-12-07
Operation Phoenix
Classification: TESTED (regression checkpoint)
Certification: TT-0 Uncertified

## Evidence
- Operator: Founding SysOp Gerry
- Environment: isolated AWS reconciliation checkout ~/radnet-reconciliation-s005
- Branch: integration/pr8-pr9
- Tested commit: 0f29356a4bddcfbe56e785ab7a14e0822d368c35
- Command: python3 -m unittest discover -s tests -v
- Operator screenshot reports 358 tests in 98.499 seconds, OK.
- Operator subsequently confirmed the requested verification in chat; raw git output was not supplied.
- GitHub branch HEAD independently matched before this evidence commit.
- Previous checkpoint: 350 tests; eight additional regressions.
- Session 0005 baseline: 313 tests; cumulative increase of 45.

## Scope
Global monotonic token bucket defaults to five attempts per second and ten initial burst tokens. Busy attempts consume the budget. Refusal counts aggregate at 60-second intervals by default with saturating counters; rejection messages are nonblocking and do not spawn workers. Settings are configurable within validated ranges.

## Limitations and next work
Global rate limiting does not guarantee fairness or prevent network-layer floods. Logging remains synchronous; aggregate refusal summaries may be lost on shutdown. Sustained-load tests, aggregate application resource budgets, physical modem qualification and authentication remain outstanding. Next: final application-resource and security review before Session 0006 closure. No production deployment or main merge authorized.
