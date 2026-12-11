# ARC 0008 — A2.14.4 Authority Ledger and identity allocation proposal

2026-12-11 | PROPOSED engineering refinement; user endorsed direction | TT-0 Uncertified

Founding SysOp endorsed logical separation of System Journal (SJ) and Authority Ledger (AL), generalized authoritative database with backup/replication, and UUID safeguards discussed immediately before asking to continue. This document captures proposed detailed engineering decisions for review, not blanket ratification of operational policy. Existing A2.3–9, A2.12, A2.13 and A2.14.1 remain binding. Reviewed members.py, authority_lifecycle.py and founding/lifecycle design records. Membership already generates uuid.uuid4() and has primary-key uniqueness; not all proposed allocation protections are implemented. Last full observed regression 650/650 in 294.862s at 3a227584fca3293beb0be63211cd969d8ea2be78, post-run checks confirmed; invocation flags not independently observed.

## D1 — Logical records and atomic projection

FAR preserves sealed founding configuration. AL records immutable grant issuance and subsequent authorized lifecycle events; SJ records operational happenings, optionally correlated by operation UUID, with no sensitive governance details by default. Distinct access controls and retention requirements. Keep AL and current authoritative permission state in the same registry DB transaction initially. Current state is a derived materialized projection for efficient checks, not an independently editable source of authority. Event plus projection plus required success audit commit or roll back together. Mismatch denies affected protected operations pending authorized reconciliation. No unqualified cross-file atomicity claims. SJ notifications after commit via future qualified coordination; required security audit is not optional SJ notification.

## D2 — Event identity, order, provenance

Station-local monotonically increasing committed event sequence with unique event UUID and operation correlation UUID; no reuse of committed identities or sequences. Sequence orders station events, not wall-clock time or network-wide order. Grant UUID distinct from event UUID. Preserve issuer, recipient, actor, action/resource/station scope, original grant and parent lineage, prior/new state, issuance/lifetime, event type, reason code, governing authorization reference and time evidence. Minimize personal data and secrets; no passwords, tokens, raw session handles or arbitrary sensitive notes. Immutable original grant attributes, authorized new events only. Terminal grant states cannot be resurrected. Distinguish routine retirement from compromise/invalid provenance. Historical replay must establish authority at issuance from ordered trusted events, not assume current grant flags establish historical legitimacy. Exact time source and event authorization still open.

## D3 — UUID allocation and collision containment

New local identities use standard CSPRNG-backed UUIDv4; canonical nonzero UUID validation for existing/foreign records, version policy explicit before migration. UUID is identifier, not credential. Uniqueness enforced within typed identity namespaces, references include station/type as appropriate; decide whether a station-wide allocation registry is needed before claiming global cross-table uniqueness. Bounded retries only for fresh local allocation collisions, never for import/replay or already assigned identities. Fail closed on repeated collision or RNG failure; proposed experimental maximum three attempts, not ratified operational limit. Same identifier with conflicting provenance/content quarantined, never overwrite. Exact replay idempotent only after comparison of canonical content and trusted origin. Preserve IDs on backup/restore/replication; genuinely new station requires explicit new identity and no inherited governance or credentials. Member numbers remain station-local sequential non-reused. UUIDv4 has 122 random bits, not guaranteed collision-free.

## D4 — Integrity and recovery

Append-only application and DB constraints, canonical event encoding and optional hash chain as corruption detection. Hash chain alone cannot prove authenticity or detect replacement of entire DB by privileged actor. External trusted checkpoint/anti-rollback and backup/restore/fencing design required before operational activation. One authoritative writer initially; no multiwriter replication or automatic failover. Qualified SQLite consistent backup, no naive copy of live WAL database. Restored copy stays non-authoritative until freshness and authority reconciliation, sessions invalidated, writer fencing established. If history unavailable or trust cannot be established, protected administration remains disabled. Do not silently reopen FAR or resurrect revoked grants. Recovery procedures must remain usable by personal stations as well as organizations.

## D5 — First experiment and acceptance

Disposable fixture only, no real grant issuance or role changes. Start append-only grant-event representation and deterministic projection replay using bounded synthetic records and explicit sequence/order. Test duplicate event/grant UUID, out-of-order/missing event, wrong station/actor/parent, invalid state transition, immutable grant attributes, historical issuance-time eligibility, exact expiry, projection mismatch, event/projection atomic rollback, collision injection, and replay determinism. Separate pure structural replay from proof of actual administrative authorization; do not claim supplied synthetic flags are trusted. Later qualify DB persistence, transaction/session-bound administration, checkpoint recovery and independent review. Bounded reads and explicit overflow rejection; do not silently truncate history. No test count claimed. No production DB schema changes, main merge, replication activation or First Contact changes.

## Proposed companion maxims

Separate operational history from the history of authority, but preserve the relationship between them.
Identity is allocated, never recycled.
Improbability is not a substitute for integrity.
History establishes authority; current state makes it usable.

Explicit R&I pending for maxims and detailed D1–D5. No executable changes authorized by this document alone.
