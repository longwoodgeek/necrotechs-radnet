# ARC 0007 — Tiered qualification workflow

2026-12-08 | PROPOSED operational detail; SysOp endorsed targeted testing while retaining full regression | TT-0 Uncertified

Full regression remains mandatory at qualification gates. Never sacrifice the integrity of the test for the comfort of its result.

| Tier | Scope | Trigger |
|---|---|---|
| T1 | Focused tests for changed behavior | Every executable change |
| T2 | Related component/integration tests, including affected dependencies | Component completion or shared-interface change |
| T3 | Selected adversarial, concurrency, failure and mutation tests | Security-sensitive changes; repeat impacted historical audits |
| T4 | Full instrumented regression, warning audit, exact SHA and clean tree | Major qualification milestone, before merge, session closure; post-merge baseline as applicable |
| T5 | Platform, hardware, resource/load and independent security qualification | Release/certification gates |

Tiers are cumulative as applicable, not replacements for full qualification. Escalate immediately for uncertain impact, schema/credential/transport changes, regressions or shared infrastructure changes. Documentation-only commits may carry forward execution evidence only after verified diff demonstrates no executable/configuration/test behavior change; preserve exact tested SHA and later documentation SHA separately. Never silently skip tests, reduce scrypt cost, or substitute mocks for required real cryptographic or process qualification. Record scope, command, runtime, platform, exact SHA and omissions. No timing target overrides correctness. No automated runner or CI policy change made by this document.

A1.3 extended focused suite: 34/34 in 69.903 seconds. Prior full regression 466/466 in 177.741 seconds. Expected 500-test integrated regression approximately 248 seconds, not measured. Next gate: selected session mutation cases, implementation review, then full regression. Proposed title: The Five Hundred — The Fellowship of the Ping; SysOp quip: and in the darkness run WINBIND!

No main merge, remote authentication or production deployment authorized.
