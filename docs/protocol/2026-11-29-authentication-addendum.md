# Chapters 05–06 — Authentication and recovery
Ratified policy digest, reconstructed from design discussion summaries; not a verbatim transcription or final requirement-ID mapping. Reconcile against original ratification records before freezing individual AUTH-001–009 and RCV-001–010 assignments.

## Authentication
- Generic member-facing failures; specific diagnostics restricted to authorized operators.
- Never record credential secrets in audit records.
- Progressive throttling and station-wide resource protection; failed attempts alone must not automatically lock a target account.
- Founding SysOp follows the same authentication rules as members; targeted exceptions must be explicit, narrow and auditable.
- Monitor suspicious activity locally; evidence and uncertainty inform authorized response, not automatic punishment.
- Authority grants responsibility, not immunity.

## Operation Phoenix
- Ten cryptographically random single-use recovery codes, printable or saveable offline.
- Store digests only; replacement sets invalidate previous sets.
- Code consumption and password replacement must be atomic; failure must not consume a code.
- Preserve member UUID, number, history, recognitions and permissions.
- Recovery may clear only an explicitly password-related lock; never remove administrative restrictions or restore revoked authority.
- Founding SysOp follows the same recovery principles. No universal override or mandatory email, SMS or cloud service.
- SysOp-assisted recovery requires explicit authorization, identity validation and audit.
- Recovery shall resolve the condition for which recovery was authorized, and nothing more.

## Implementation status
C3A ordinary password replacement is the existing software checkpoint. C3B generation, C3C redemption and C3D hardening are pending. Current general security lock must not be silently cleared. Proposed, not frozen: 128-bit random codes, SHA-256 digests, generation UUID, transactional replacement, plaintext returned only after successful commit. Exact throttling thresholds, session policy and lock classification remain open.
