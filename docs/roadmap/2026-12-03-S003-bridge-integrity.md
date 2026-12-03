# S003 — Reconciliation batch 7

Ratified by founding SysOp on 2026-12-03.

- REC-029: Validate declared record count and package integrity before import; preserve incomplete bundles for recovery.
- REC-030: Reject ambiguous JSON keys, invalid encoding and malformed required fields; define consistent byte limits.
- REC-031: Track committed records and safely resume interrupted imports without duplicates or silent loss.
- REC-032: Identify lossy conversions and truncation; preserve original content where authorized and supported.
- REC-033: Document unsupported features including reply reconstruction and moderation propagation; never imply full synchronization.
- REC-034: Maintain separate MIT RadNet and GPL AXIS implementations communicating through a documented exchange format.

## Ratified maxim

**Preserve the message. Preserve the meaning. Preserve the origin.**

## Ratified acceptance experiment

Alpha (RadNet), Bravo (AXIS), Charlie (RadNet): exchange original messages both directions; exercise CP437/Unicode conversion; interrupt transfer; repeat import; introduce conflicting origin claims; deliver reply before parent; verify restricted boards remain local. Full triangular forwarding is a future target, not current AXIS capability. Coordinate AXIS-side changes with Rev; no unilateral changes authorized.

## Evidence and boundaries

Static review of PR8 head 25f6156121f0438a50ef446ab44eae5ee9440f5a docs/axis-bridge-bundle-v1.md and tests/test_bridge.py (10 tests), plus AXIS tree b9372d52296efb7e3298b1b6160df785a0427221 tools/bridge/bridgebundle.cpp. Record count not validated on either reviewed importer; character vs byte line limits differ; AXIS conversion can lose Unicode and does not reconstruct replies; imported messages excluded from AXIS exports. Exact package integrity mechanism and recovery transaction design pending. No independent execution, source copying, implementation changes, merge or deployment.
