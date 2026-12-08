# ARC 0007 — Authenticated session architecture

2026-12-08 | PROPOSED / design gate | TT-0 Uncertified

## Mission and current boundary
Build trusted-local human authentication sessions before any terminal integration. Current Credentials.verify is a local Boolean proof, not a session grant. Members uses station-scoped SQLite registry, BEGIN IMMEDIATE writes, active/suspended/revoked status and security lock. Recovery replaces credentials atomically and deletes the entire recovery batch. Existing transport SessionGuard handles monotonic socket deadlines; terminal SessionPolicy deliberately denies remote posting/export. Preserve all these boundaries. No plaintext Telnet password or recovery input, remote credential endpoint, production deployment or new authority.

## Proposed A1 local session model
- Server-owned opaque handle, random 256-bit identifier held in process memory, no serialized bearer credential, no client-selected principal or role. Bind to station UUID, member UUID and owning connection/context; never transfer across connection, process or restart. Session state is not a permanent identity.
- States: anonymous -> authenticated -> terminated. Logout, expiry, invalidation or disconnect terminate; reauthentication creates a fresh handle, never resurrects an old handle. Failed proof leaves anonymous state. System identities cannot log in.
- Proposed starting limits for qualification: 15 minutes idle, 60 minutes absolute authentication lifetime, monotonic clock; exact boundary rejects. Only accepted meaningful caller activity may renew idle deadline, never beyond absolute lifetime. Transport deadlines remain independent and may terminate earlier. Configurable bounds and global/session-per-member capacity subject to ratification; no implicit eviction or unbounded accumulation.
- Multiple legitimate connections per member are a policy question; proposed default one active authenticated session per member per process in A1, fail closed if already active, not a claim of cross-process exclusivity. Recovery-key exclusivity is a different requirement. Do not implement policy until ratified.
- Authentication and authorization separate. A1 grants only an identity context, no role, posting, export, moderation or SysOp powers; even member #0 does not bypass authentication. Existing trusted local development console remains explicitly unauthenticated/unverified until later integration.

## Atomic proof and invalidation
- Additive persistent per-human security generation (non-reusable random value or monotonically increasing integer, choose after schema review). Initialize existing identities safely, ensure new humans covered, validate schema; missing/malformed generation fails closed.
- Invalidate on credential deletion/replacement (normal rotation, recovery, revocation), security lock transition and account status transition, relevant login/profile removal or alteration. Unlock or unsuspend must never revive a previously issued session. Preserve permanent member UUID and recognitions. Triggers and supported APIs share same SQLite transaction as mutation; rollback must preserve generation and session eligibility. No-op state writes should not revoke unless explicitly requested.
- Capture eligible credential and generation in one consistent read; perform real scrypt outside DB write locks; then recheck credential, eligibility and generation in BEGIN IMMEDIATE before publishing proof. Do not issue a session merely because a separate earlier Credentials.verify returned true. A lock/unlock or suspend/resume cycle during proof must invalidate stale proof even if final state looks identical. Use public/internal proof helper with shared credential validation, not duplicate crypto policy. Never log passwords, digests, recovery codes or session handles.
- At each session use, revalidate generation and eligibility against authoritative local registry, fail closed on unavailable DB. A check followed by later privileged mutation is insufficient: future authorization must verify actor/session and permissions in same transaction as protected operation, or define an equivalent atomic boundary. Current A1 does not implement such operations; journal/registry separate database coordination remains OPEN.
- Process-local session registry requires thread-safe ownership, expiry pruning and bounded memory, explicit close/cleanup. Never use a SQLite connection across threads without documented ownership. Do not hold global registry lock during scrypt or DB wait; document lock ordering and race linearization. Cross-process invalidation uses persistent generation, not shared in-memory state. Process restart invalidates all local session handles; no persistence or automatic login.

## Audit and abuse protection
- Record successful session creation/termination and invalidation reason as appropriate, UTC timestamps for evidence only; never use wall clock for expiry. No raw handle, secret, or unauthenticated claimed identity in logs. Audit durability, bounded refusal logging, failure handling and actor attribution policy OPEN. No password guessing endpoint. Before remote authentication require global and per-source/account admission, bounded cross-process hashing resources, enumeration resistance, secure channel and independent review. Existing scrypt semaphore is per-process only.
- Remote design remains separate: authenticated confidential transport, explicit channel binding and threat model, no reliance on Telnet option negotiation, modem reports, loopback or asserted identity alone. No federation session transfer; identity travels, authority stays local.

## Qualification plan
1. Additive generation migration, idempotence, existing members, new allocation and malformed schema.
2. Lock/unlock, suspend/resume, revoke, password rotation, recovery, rollback; no session revival after state reversal. Separate DB connections and independent processes.
3. Correct/incorrect proof, system/locked/suspended/revoked rejection, stale proof race, real scrypt, exact expiry boundaries, idle renewal bounds, logout/disconnect, restart, wrong station/context, stale handle rejection.
4. Concurrent issuance, capacity, cleanup and fail-closed DB errors; adversarial interleaving, selected mutants, full regression/resource audit. Test count not assumed.
5. Later authorized operations checked atomically, secure transport and hardware qualification before any remote credential exposure.

## Decisions requested
Ratify A1 local-only architecture, provisional idle/absolute limits, and whether one or several concurrent sessions per member are desired. Founder lock recovery remains separate. Do not implement or activate network authentication at this gate.

## Companion maxims
Ratified: Recover the credential, not the authority. Identity travels. Authority stays local. Never sacrifice the integrity of the test for the comfort of its result.
Proposed: Authentication proves identity. Authorization grants action.
