# ARC 0008 — A2.14.2–3 delegation and lifecycle test design

2026-12-11 | AGREED direction; isolated testing authorized | TT-0 Uncertified

Founding SysOp endorsed bounded delegation, avoiding infinite redelegation and circular return to founder, then requested proceeding with testing after the lifecycle discussion. Existing ratified A2.3–5, A2.8–9 and A2.14.1 remain authoritative. Detailed role matrix, administrative authority, FAR bootstrap, real grant issuance and trusted time remain open. Companion maxims from discussion remain proposed pending explicit R&I; this is not blanket operational approval.

## Isolated qualification slice

Exercise, delegate, redelegate and revoke are distinct capabilities. An issuing grant must be currently exercisable and explicitly delegable, within exact station/action/resource scope, with remaining depth decreasing on each hop. Default zero depth. A single lineage must support the entire requested grant; combining unrelated grants cannot reset depth. Reject self-delegation and any recipient in the ancestor chain. Preserve provenance. Breadth limits and exact operational maximum depth remain open; experimental fixture bound is eight hops, not an operational policy.

Lifecycle: active, suspended, quarantined, expired, revoked and invalid (invalid original authority). Suspended/quarantined may return to active only via authorized review, not automatic recovery. Expired, revoked and invalid terminal for that grant; new authority requires new identity. Ordinary retirement of issuer does not invalidate valid downstream grants; affected suspect grants require quarantine, invalid lineage must not confer authority. Initial tests model a single grant state and new issuance against one complete synthetic lineage, not downstream incident selection or role composition. Time-limited child cannot exceed parent lifetime. Exact expiry denies; supplied time is synthetic, not trusted-clock qualification. Moderator removal restriction remains ratified, but actor-specific lifecycle administration is not implemented in this slice.

## Planned acceptance

DEL-01 exact scope, actor, active eligibility and explicit delegation; DEL-02 depth consumption and zero exhaustion; DEL-03 self/circular rejection, malformed lineage and no cross-station authority; DEL-04 child lifetime containment and expiry; LIFE-01 state transition restrictions and immutable historical fields; LIFE-02 expiry terminal, no reinstatement beyond lifetime; LIFE-03 ordinary issuer departure distinct from invalid provenance (future authoritative graph and incident tests). Maps AUTH-03/04/05/07/12. No operational privilege or durable storage changes. No production deployment or main merge.

Previous observed full regression 603/603 in 295.606s, post-run SHA 591c0263aaa8be0a4f67114b5e93b849bbe6f210 and warning scan/clean tree confirmed; invocation flags not independently visible. New qualification must not rely on earlier test results alone.
