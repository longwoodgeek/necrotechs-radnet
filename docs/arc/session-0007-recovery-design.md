# ARC 0007 — Recovery code design gate

2026-12-07 | DECIDED: single-use recovery and account-wide exclusion | PROPOSED: implementation details | TT-0 Uncertified

Founding SysOp approved beginning recovery development and explicitly required prevention of concurrent successful use of two DIFFERENT valid recovery keys for the same account. Same-key replay must also fail.

## Proposed first local implementation
- Trusted local API only; no network endpoint, interactive login or authority grant.
- Issue a bounded batch of eight independently generated 256-bit random codes, only after verifying the current password and rechecking account and credential state within a write transaction. Store SHA-256 digests of high-entropy codes, not plaintext. Return plaintext only after commit; no logs.
- A batch is one account-wide recovery generation. Implementation may represent the generation by its set of unique digests; successful recovery invalidates the entire set atomically, not just the submitted code. Reissue also invalidates the prior batch.
- Before hashing a replacement password, check code eligibility; after hashing, recheck current credential and code inside BEGIN IMMEDIATE. Only one replacement for a generation may commit, even across processes or different codes. Do not hold write locks during scrypt.
- Password replacement, credential deletion and member revocation invalidate outstanding codes. Failure to commit must preserve old credentials and codes.
- Conservative first policy: active, unlocked human accounts with existing credentials only; no recovery for suspended, locked, revoked or system accounts. Separate founder lock recovery remains OPEN. No change to permissions, identifiers, recognitions or status. No automatic recovery-code reissue.
- Audit successful issuance/recovery in same transaction with member UUID, action and UTC time; never log secrets. Trusted local actor attribution only; authenticated actor/session audit integration remains OPEN.
- Keep schema additive and retain existing journal compatibility. No public transport or production use.

## Qualification
Same-code replay; different-code sequential and overlapping attempts; issuance/rotation invalidation; wrong account/code; rollback; revocation; locks/suspension; system exclusion; reopen persistence; no plaintext storage; unchanged identity; full regression and warning audit. Cross-process concurrency and resource qualification remain required.

## Ratified maxim (DECIDED)

**Recover the credential, not the authority.**

Founding SysOp Gerry explicitly ratified this maxim (R&I) on 2026-12-07. Credential recovery must never confer new authority, bypass administrative restrictions, or alter permanent identity.
