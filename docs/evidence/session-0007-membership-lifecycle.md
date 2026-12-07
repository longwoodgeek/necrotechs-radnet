# ARC 0007 — Membership lifecycle qualification

2026-12-07 | Operation Phoenix | TESTED (focused scope) | TT-0 Uncertified

AWS isolated checkout: ~/radnet-reconciliation-s005, integration/pr8-pr9.
Operator screenshot confirmed HEAD 1d86da88fb4a649564a45a85ff601d9769b204de before test execution; GitHub HEAD independently matched before evidence commit.
Operator screenshot: Ran 7 tests in 4.785s, OK, following focused test_membership_lifecycle.py instructions.
Tests committed at a24ae3bc72d11eb1f528e71aa99dd57b650f169d.

Covered: identity and credential persistence across connection reopen; independent lock/suspension; revocation and obscuration; rollback of failed revocation; revocation during enrollment and verification via separate connections with deterministic injected interleavings; founder and system identity boundaries. Uses disposable databases and real scrypt. Connection reopen is not a full process restart test; interleavings are not sustained concurrency qualification.

Previously requalified 70 membership/credential tests; cumulative focused evidence 77/77. Prospective full regression count 407, not yet executed together. No application code modified. No production access or merge authorized.

Next: recovery code design, including issuance, single-use atomic consumption, revocation, credential replacement, lock/suspension policy, and audit attribution; review canonical requirements before implementation. System application enumeration remains PROPOSED/OPEN.
