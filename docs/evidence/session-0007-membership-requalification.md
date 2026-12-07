# ARC Session 0007 — Recovered membership baseline

Date: 2026-12-07. Operation Phoenix. TT-0 Uncertified.
AWS isolated development checkout: ~/radnet-reconciliation-s005.
Branch: integration/pr8-pr9. Operator-confirmed SHA 537610aec227e0e118c5b4d0b7c745a0475ebc5e.

## TESTED
Operator screenshots show test_members.py: 34 tests, 0.142 seconds, OK; test_credentials.py: 36 tests, 21.690 seconds, OK. Total 70/70 focused requalification. These are existing tests within the 400-test baseline, not new tests. Actual execution supersedes preliminary manual count of 67.

## Source inventory
radnet/members.py and radnet/credentials.py and their tests are present. Original feature/founding-users-v0.8 is an ancestor of integration/pr8-pr9 (69 commits behind at intake); no repeat merge required.
Members implements local SQLite registry, station UUID, atomic sequential allocation, permanent identities and login reservations, status/lock separation, profile obscuration and recognitions. Credentials implements local scrypt enrollment, verification, atomic password replacement and revocation cleanup. Both explicitly trusted local APIs, not remote authorization boundaries.

## OPEN
Recovery code design and qualification; role enforcement and system function locks; confidential authenticated session transport; resource qualification of scrypt (approximately 128 MiB working memory per derivation); schema and lifecycle invariants across components. No remote login or write enablement authorized. No production data accessed or changed.

## Next
Review cross-component persistence and account lifecycle invariants, then design recovery before implementation. Preserve existing schema and journal compatibility. No main merge or production deployment.
