# ARC 0007 — A1.1 persistent security generation

2026-12-08 | PROPOSED implementation design under ratified A1 | TT-0 Uncertified

Ratified A1: trusted-local authentication only; four sessions per member, 32 per process by default, 15-minute idle and 60-minute absolute expiry, no automatic eviction. No remote authentication, authority grant, main merge or production deployment.

## Representation and migration
Propose additive security_generations_v1 table keyed by permanent human member UUID, with a 32-byte random generation BLOB, unique and NOT NULL with strict type/length checks. Generation is an internal invalidation marker, not an authentication secret or bearer token. Use SQLite randomblob(32) in transactional triggers; collision/constraint failure aborts the operation rather than allowing stale authentication. Random generation avoids counter wraparound; database restore is a separate trust boundary and must terminate all live sessions before reopening/restoring registry. No claim of mathematical collision impossibility.

Initialize only after membership and credential schema validation. Existing human identities receive exactly one generation; system identities receive none. New human identity insertion creates its generation in the same transaction. Initialization is idempotent, never silently resets existing generations or repairs an unrecognized partial schema. Validate generation schema, required triggers and coverage; fail closed for absent, malformed or inconsistent state. No destructive migration. No credential or identity changes during initialization.

## Invalidation
Use transaction-coupled triggers for human account status or security lock changes (actual changes only), credential INSERT and DELETE (normal replacement and recovery may advance twice; only inequality matters), and human login/profile insertion, deletion or login change. Display name and recognition changes do not invalidate. Credential UPDATE already prohibited by existing schema. Revocation may trigger more than one change; all changes atomic. Ensure trigger updates affect exactly one generation row or abort for existing human; new identity creation and initial profile insertion ordering must be qualified. System identity operations must not gain a generation. Missing generation must never allow proof or session creation.

Read generation with eligible credential in the same snapshot; recheck after hashing and inside the transaction before proof publication. Generation must not be exposed in user-facing displays or audit output. Existing Credentials.verify remains a Boolean local API until A1.2; no authority conferred. Do not hold SQLite write locks while hashing.

## Qualification
Existing/new humans, founder, system exclusion; idempotent migration and incompatible schema rejection; credential enroll/delete/rotation/recovery; lock/unlock and suspension/resumption ABA; no-op writes; profile/login changes; unrelated metadata and account isolation; rollback; separate connections and independent processes; missing/malformed generation fails closed. Verify prior credential/recovery behavior, no session implementation in A1.1. Selected mutation tests and full regression after implementation. Backup restore coordination and station-wide session cap remain open.

## Design limits
SQLite triggers are defense in depth for supported local database operations, not protection against an attacker with unrestricted database/schema write access. Validate expected schema and define restore coordination before session integration. Exact implementation and migration review precede coding.

## Implementation checkpoint — 2026-12-08
IMPLEMENTED, not execution-qualified: radnet/security_generation.py (70d98099e1e81da3dd4bbf53a5b2326f2787ce3a), tests/test_security_generation.py (f1273744d14b90fad0b4613d58c5197b153dce97), 18 focused tests. Explicit initialization after Credentials.initialize; no automatic activation, no session grants. Exact schema validation is conservative and may reject semantically equivalent legacy DDL. Current marker lookup validates extension schema and coverage within a read snapshot; dependency revalidation at authentication boundary and scaling cost require review. Separate-connection test included; independent-process, mutation and full regression qualification pending. Existing main remains unchanged. Expected suite count 445, not yet measured. Prior post-merge local SHA/warning attestations remain pending.
