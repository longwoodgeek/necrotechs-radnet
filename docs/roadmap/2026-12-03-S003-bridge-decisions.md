# S003 — Reconciliation batch 6

Ratified by founding SysOp on 2026-12-03.

- REC-023: Share session policy and resource management while preserving specialized listeners and existing restrictions.
- REC-024: Preserve portable origin references across transfers with explicit trust status; claimed origin is not authenticated identity.
- REC-025: Detect conflicting content sharing an origin ID rather than silently treating it as a duplicate.
- REC-026: Preserve unresolved reply relationships for later reconciliation when parents arrive.
- REC-027: Make duplicate detection atomic with insertion during imports.
- REC-028: Require explicit export authorization and board selection before exchanging material.

Source review: baseline 8ec861a4b2e56c83c9bd6aba44e14e2518bf0f84 radnet/doorbell.py and radnet/interactive_doorbell.py; PR8 head 25f6156121f0438a50ef446ab44eae5ee9440f5a radnet/telnet.py and radnet/bridge.py. Static inspection only. Shared architecture remains a design direction; exact interfaces, conflict handling, reply reconciliation and authorization implementation pending. Next review bridge tests, format specification, AXIS-side implementation and malformed input handling. No code changes, independent tests, merge or deployment.
