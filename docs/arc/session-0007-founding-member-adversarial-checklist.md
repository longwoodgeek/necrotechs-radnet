# ARC 0007 — Founding member adversarial qualification checklist

2026-12-08 | PROPOSED test plan, not executed | TT-0 Uncertified

The SysOp asked what real users are likely to break first. Working hypothesis: navigation, interrupted sessions, terminal/modem interoperability and confusing lifecycle behavior are more likely early reports than core cryptographic failures. This is engineering judgment, not measured probability.

## Scenarios
- Disconnect during menu selection, read, reply and save; distinguish committed operation from navigation failure; no duplicate retry or falsely reported write.
- Malformed encoding, pasted long text, unsupported terminal controls, CP437/UTF-8 mismatch, unusual screen sizes, rapid repeated commands.
- Reconnect after dropped links, stale session cleanup, four simultaneous legitimate device sessions, fifth rejected without eviction; logout one without affecting others.
- Idle vs absolute authentication expiry vs independent transport deadline; exact boundaries and clear user messages.
- Concurrent local writes and, only after separately authorized secure remote writes, simultaneous posting from devices. Do not enable remote posting for this checklist.
- Password change, recovery, lock/unlock and suspension/resume with multiple active sessions; no stale-session resurrection; no loss of permanent identity or recognitions.
- Real modem and radio interoperability, retraining, delay, loss, reconnect and bandwidth changes. Historical Rev evidence is not current hardware qualification.
- Recovery-code handling and user-facing instructions; never collect actual secrets in bug reports.
- Capacity, constrained SBC resources, storage failure, restart, unavailable membership registry and degraded journal behavior.

## Reporting
Record tested commit, hardware/OS/runtime, transport and terminal encoding, reproduction steps with synthetic identities, expected and actual behavior, reproducibility, redacted evidence, and impact. Distinguish TESTED / DECIDED / PROPOSED / OPEN; no personal data, credentials, recovery codes, session handles or unredacted private journal contents. Preserve original evidence; test only isolated authorized environments. Do not invite testers onto a production or public unauthenticated endpoint. Triage integrity/security defects before convenience issues; reproducible regression test before fix when practical. Preserve contributor attribution.

Companion maxim: Never sacrifice the integrity of the test for the comfort of its result.

## Recognition — Order of the Broken Goose
DECIDED by Founding SysOp #0, 2026-12-08: future recognition for the first qualifying reproducible bug report from another member. Rev is excluded from this particular first-report competition because his founding-member fixes precede it; this is not an exclusion from other recognitions. Find it. Reproduce it. Document it. Help us fix it. No award issued yet; final eligibility adjudication remains with the SysOp.
