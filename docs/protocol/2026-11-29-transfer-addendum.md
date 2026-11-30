# Chapter 08 — Ratified communications addendum
Ratified 2026-11-29. Implementation and verification pending. Supplements the November 27 protocol draft; does not supersede existing POP requirements.

## Bubble Transaction Tracking
BPT-001 Unique transaction identity.
BPT-002 Count each committed item once.
BPT-003 Resolve each item only on valid unique recipient acknowledgment.
BPT-004 Duplicate acknowledgments are harmless.
BPT-005 Persist transaction and item state.
BPT-006 Complete parent only when manifest is closed and all required items acknowledged.
BPT-007 Distinguish failure, expiration and cancellation from success.
BPT-008 Resume and reconcile transactions.
BPT-009 Support progress queries.
BPT-010 Delivery does not imply human reading.

Bubble Monitor: aggregate active transactions, generated, popped and outstanding items; distinguish failed or expired items. The ticker informs; the ledger remembers.

## Persistent Resumable Transfers
PRT-001 Persistent unique transfer identity.
PRT-002 Individually identifiable segments.
PRT-003 Segment integrity verification.
PRT-004 Progress survives application and station restarts.
PRT-005 Avoid unnecessary retransmission of verified segments.
PRT-006 Safely handle duplicates and out-of-order segments.
PRT-007 Resume across compatible transports.
PRT-008 Verify full-file integrity before completion.
PRT-009 Never present partial files as complete.
PRT-010 Authorized pause, resume and cancellation.
PRT-011 Resource-aware segment sizing and pacing.
PRT-012 Authenticated acknowledgments and protected transfer state.
PRT-013 Emergency traffic takes precedence over ordinary transfers.
PRT-014 Preserve progress when preempted.
PRT-015 Configurable interrupted-transfer retention, target maximum 72 hours.
PRT-016 Explicitly record and report expiration.
PRT-017 Reserve receiving storage before acceptance.
PRT-018 Protect minimum EMCOMM storage capacity.
PRT-019 Allocate additional store-and-forward capacity.

Ordinary transfers cannot consume protected emergency reserves. Expiration does not delete the original source. A lost connection should not mean lost progress.

## Open engineering decisions
Segment sizes, wire format, acknowledgment batching, authentication, clock uncertainty, expiry start/reset semantics, storage quotas, reconciliation and transport-specific regulatory constraints. No universal reserve size approved. Proposed tests: interrupted transfer, reboot, power loss, corrupted segments, lost receipts, duplicates, transport switch, source modification, capacity exhaustion, emergency preemption and expiry. No tests executed for this addendum.
