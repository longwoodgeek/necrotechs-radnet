# ARC D-01.3 — Verification, continuity and repair

**Ratified by Founding SysOp #0 · December 23, 2026 · TT-0 Uncertified**

- **Preserve what was. Protect what is. Permit what can safely continue.**
- **A damaged record is a reason to investigate, not a reason to forget.**

## Option C — Continue only where isolation is proven

Serve independently verified, permitted content during checks. Quarantine confirmed damage and affected dependencies. If the primary journal cannot safely accept writes, use a separate continuity journal for eligible activity. If safe isolation cannot be established, fall back to Option A, suspend writes and restrict access to controlled recovery. A timeout, lock or inspection limit means verification is incomplete. It establishes neither corruption nor health.

### Verification policy

Check incoming events, relationships and transaction consistency immediately. Verify changes incrementally between trusted checkpoints. Run configurable scheduled full scans and allow on-demand checks of selected records or the whole journal. Require full verification of affected history after recovery, suspected alteration or checkpoint invalidation. Include the whole journal when the affected scope is unknown.

Record the sequence reached, event count, integrity evidence, method and version, time and clock confidence, and outcome. Validate the checkpoint against the history it covers before relying on it. A sequence number alone cannot establish that earlier records remain intact. Retain full verification on append until a replacement demonstrates equivalent detection of historical alteration.

## D-01.3.1 — Persistent damage map

Assign each confirmed incident a durable ID. Record affected event references, detection time and method, fault type, affected dependencies, preserved evidence location, operational impact, recovery attempts and status. Preserve incident history across restarts and after resolution. Keep the original evidence intact. Protect sensitive details from public status displays.

## D-01.3.2 — Station health

| Plain-text state | Operator meaning |
| --- | --- |
| NORMAL | Normal qualified operation |
| VERIFYING | Background checks in progress while permitted service continues |
| DEGRADED | Damage isolated and affected records quarantined |
| CONTINUITY | Permitted new activity goes to a separate journal |
| RESTRICTED | Safe isolation cannot be established. Suspend writes and restrict access. |
| RECOVERY | Controlled reconstruction and reconciliation underway |

Always provide plain text for monochrome terminals, screen readers and constrained links. A running check must never conceal a restriction or imply that damage has cleared.

## D-01.3.3 — Background verification

Prioritize operational communications. Slow verification under load and use idle capacity when available. Respect memory, battery and thermal limits. Resume only from a validated checkpoint. Track outstanding work and surface overdue checks so verification cannot be silently deferred indefinitely.

## D-01.3.4 — Continuity journal

Require a trustworthy durable destination. If storage itself is suspect, a second file on that same suspect medium is insufficient. Refuse durable writes when no safe destination exists. Preserve normal authentication, authorization, audit and privacy requirements. Deny any action whose prerequisites cannot be verified.

Keep continuity events distinct and preserve their origins, ordering and references. Verify both histories and explicitly reconcile duplicates, conflicts and unresolved dependencies before returning to normal operation. Preserve the reconciliation record and the original evidence. Continuity grants no additional authority.

## D-01.3.5 — Tiered self-repair

Apply the most restrictive applicable tier first.

| Tier | Condition | Permitted response |
| --- | --- | --- |
| A · Manual | Sensitive or authority-bearing record | Notify the SysOp and await authorized manual handling. No automatic retrieval or restoration. |
| B · Review | Other content with uncertain eligibility or evidence | Where permitted, locate and retrieve a candidate, check it separately and await approval. Keep unresolved uncertainty visible. |
| C · Automatic | Explicitly eligible content with independent evidence sufficient to verify the replacement | Preserve the damaged original, document verification and record recovery as a new event. |

A matching peer identifier alone cannot establish eligibility or authenticity. Respect suppression, privacy and retention rules. Record attempts, sources, outcomes and approvals. Never silently overwrite history or restore privileges by replay.

## Proposed qualification exercises

- Introduce one damaged record and dependent replies into a disposable journal. Verify that unrelated permitted content remains available, then make isolation uncertain and verify lockdown.
- Interrupt a scan, invalidate its checkpoint and restart. Confirm the damage map survives and the invalid checkpoint cannot skip verification.
- Simulate unavailable storage, uncertain authority and interrupted reconciliation. Check that no false receipt, duplicate event or expanded authority results.
- Exercise all three repair tiers, including a conflicting peer copy and a suppressed record. Check preservation, review and audit history.

These are requirements and proposed tests. No implementation or qualification is claimed. See [D-01.1](d-01-1-journal-reconstruction.md), [D-01.2](d-01-2-storage-and-archives.md) and the [remaining agenda](../discussions-to-have.md).
